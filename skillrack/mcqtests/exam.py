"""MCQ exam flow (terms -> start -> answer -> end) over httpx.

State-changing: taking starts the timer; ending records the attempt.
Only run with explicit user approval. Never send mp/enterbtnpf/completepf.

Every control is discovered from the live page (button labels, widget
config, form fields, PrimeFaces ``onclick`` actions). Anything that
cannot be discovered fails loudly instead of guessing an id.
"""

from __future__ import annotations

import re

import httpx

from .. import nav, scheduled
from ..datatable import page_payload, post_page
from ..htmltext import html_to_text
from ..htmlutil import (
    control_text,
    find_button,
    first,
    iter_nodes,
    node_id,
    parse_html,
    widget_id,
)
from ..partial import (
    PartialResponseError,
    parse_pf_ab,
    partial_updates,
    viewstate_of_partial,
)
from ..session import Form, find_form_with_field, form_view_state, parse_forms
from .models import (
    EXAM_CENTER_PATH,
    EXAM_PATH,
    McqInstructions,
    McqOption,
    McqQuestion,
    McqTestError,
)
from .parsers import parse_exam_question, parse_exam_state, parse_mcq_instructions
from .schedule import schedule_test

__all__ = [
    "AnswerProvider",
    "McqInstructions",
    "McqOption",
    "McqQuestion",
    "accept_terms",
    "open_mcq_exam",
    "page_exam",
    "parse_exam_question",
    "parse_exam_state",
    "parse_mcq_instructions",
    "schedule_test",
    "start_mcq_test",
    "submit_exam_end",
    "take_mcq_test",
]

SUBMIT_CONFIRM = "SUBMIT"
END_TOO_EARLY_RE = re.compile(
    r"not consumed\s+(\d+)-(\d+)%.*?(\d+)%", re.IGNORECASE | re.DOTALL
)


class AnswerProvider:
    """Return an option label/index for a question, or None to leave blank."""

    def choose(self, question: McqQuestion) -> str | int | None:
        return None


def _exam_form(html: str, anchor: str | None = None) -> Form:
    """The exam/instructions form, anchored by a field it must contain.

    Page chrome forms also carry a ViewState -- picking the first such
    form silently posts to the wrong form (observed live), so never
    fall back to that.
    """
    if anchor:
        form = find_form_with_field(html, anchor)
        if form is not None:
            return form
    forms = parse_forms(html)
    form = next((f for f in forms if "confirmstr" in f.field_names()), None) or next(
        (f for f in forms if f.id == "exam"), None
    )
    if form is None:
        raise McqTestError("exam form not found")
    return form


def _node_by_id(html: str, element_id: str):
    return first(parse_html(html), lambda n: node_id(n) == element_id)


def _check_too_early(text: str) -> None:
    match = END_TOO_EARLY_RE.search(text)
    if match:
        raise McqTestError(
            f"site blocked ending the test: only {match.group(3)}% of the "
            f"allocated time consumed (needs {match.group(1)}-{match.group(2)}%)"
        )


def take_mcq_test(
    client: httpx.Client, *, index: int | None = None, ref_id: int | None = None
) -> tuple[McqInstructions, str]:
    """Open a scheduled MCQ test's instructions (does not start the timer)."""
    home = nav.get_html(client, scheduled.TEST_HOME_PATH, "tests home", McqTestError)
    chosen = scheduled.pick_scheduled(
        scheduled.parse_scheduled_tests(home),
        index=index,
        ref_id=ref_id,
        error=McqTestError,
    )
    html = scheduled.take_scheduled(client, home, chosen, error=McqTestError)
    return parse_mcq_instructions(html), html


def _pf_action_of(node) -> object:
    """First PF action in a node's onclick/onchange (self or descendants)."""
    if node is None:
        return None
    for candidate in iter_nodes(node):
        for attr in ("onclick", "onchange"):
            action = parse_pf_ab(candidate.attrs.get(attr, ""))
            if action is not None:
                return action
    return None


def _terms_input_name(html: str, terms_id: str) -> str:
    """Checkbox field name inside the terms widget (wrapper id + "_input")."""
    node = _node_by_id(html, terms_id)
    if node is not None:
        for candidate in iter_nodes(node):
            if candidate.tag == "input" and candidate.attrs.get("name"):
                return candidate.attrs["name"]
    return f"{terms_id}_input"


def _accept_terms(
    client: httpx.Client, html: str, terms_id: str
) -> tuple[str, str, Form, str]:
    """Post the terms toggle; return (fragment, new ViewState, form, input)."""
    input_name = _terms_input_name(html, terms_id)
    form = _exam_form(html, anchor=input_name)
    action = _pf_action_of(_node_by_id(html, terms_id))
    if action is None:
        raise McqTestError(
            f"terms control {terms_id!r} has no discoverable PrimeFaces "
            "action -- probe the live page before trusting this flow"
        )
    data = form.as_data()
    # Browser-verified (2026-12-30 capture): checkbox rides as "on",
    # behavior.event=valueChange, partial.event=change (the DOM event).
    data[input_name] = "on"
    data.update(action.ajax_fields())
    data["jakarta.faces.partial.event"] = "change"
    data["jakarta.faces.ViewState"] = form_view_state(form, McqTestError)
    resp = nav.check_response(
        client.post(form.action or EXAM_CENTER_PATH, data=data),
        "accept terms",
        McqTestError,
    )
    try:
        updates = partial_updates(resp)
    except PartialResponseError:
        return resp, form_view_state(form, McqTestError), form, input_name
    fragment = "\n".join(updates.values()) or resp
    return (
        fragment,
        viewstate_of_partial(resp, form_view_state(form, McqTestError)),
        form,
        input_name,
    )


def accept_terms(client: httpx.Client, html: str, terms_id: str) -> str:
    """Toggle the terms SelectBooleanButton (PF Ajax) to reveal Start."""
    fragment, _vs, _form, _input = _accept_terms(client, html, terms_id)
    return fragment


def open_mcq_exam(client: httpx.Client, info: McqInstructions, html: str) -> str:
    """Accept terms (if gated) and start; return the first exam page.

    The Start button only exists after the terms toggle renders it, so
    it is discovered in the toggle response and posted with the
    instructions form + rotated ViewState (browser-equivalent).
    """
    if info.start_button is not None:
        return start_mcq_test(client, info, html)
    if info.terms_button is None:
        raise McqTestError(
            "no Start Test button and no terms control on the instructions page"
        )
    fragment, view_state, form, input_name = _accept_terms(
        client, html, info.terms_button
    )
    node = find_button(parse_html(fragment), "Start Test")
    if node is None:
        raise McqTestError(
            "terms accepted but no Start Test button was rendered "
            f"(response starts: {' '.join(fragment.split())[:160]!r})"
        )
    start_id = node_id(node) or ""
    data = form.as_data()
    data[input_name] = "on"
    data[start_id] = start_id
    data["jakarta.faces.ViewState"] = view_state
    return nav.check_response(
        client.post(form.action or info.form_action, data=data),
        "start MCQ test",
        McqTestError,
    )


def start_mcq_test(client: httpx.Client, info: McqInstructions, html: str) -> str:
    if info.start_button is None:
        raise McqTestError(
            "Start Test button not found on instructions page "
            "(accept the terms gate first)"
        )
    return nav.post_button(
        client,
        html,
        info.start_button,
        info.form_action,
        "start MCQ test",
        McqTestError,
    )


def _exam_table_id(html: str) -> str:
    table_id = widget_id(html, "DataTable")
    if table_id is None:
        node = first(
            parse_html(html),
            lambda n: n.tag == "table" and (node_id(n) or "").endswith("qlisttbl"),
        )
        table_id = node_id(node) if node is not None else None
    if table_id is None:
        raise McqTestError("exam question table id not discoverable on the page")
    return table_id


def answer_exam_question(
    client: httpx.Client,
    html: str,
    *,
    radio_name: str,
    value: str,
    view_state: str | None = None,
) -> str:
    """Persist an MCQ radio selection (PrimeFaces valueChange ajax).

    Returns the updated ViewState. ``html`` is the full exam page used to
    resolve the form action/hidden fields; ``view_state`` is the latest
    response viewstate when the page has been navigated.
    """
    form = _exam_form(html)
    vs = view_state or form_view_state(form, McqTestError)
    data = form.as_data()
    data[radio_name] = value
    data["jakarta.faces.partial.ajax"] = "true"
    data["jakarta.faces.source"] = radio_name
    data["jakarta.faces.partial.execute"] = radio_name
    data["jakarta.faces.partial.render"] = radio_name
    data["jakarta.faces.behavior.event"] = "valueChange"
    data["jakarta.faces.partial.event"] = "change"
    data["jakarta.faces.ViewState"] = vs
    resp = nav.check_response(
        client.post(form.action or EXAM_PATH, data=data),
        "MCQ answer",
        McqTestError,
    )
    return viewstate_of_partial(resp, vs)


def page_exam(
    client: httpx.Client,
    html: str,
    *,
    first: int,
    rows: int = 1,
    view_state: str | None = None,
) -> tuple[str, str]:
    """Navigate the exam datatable; return (fragment, new ViewState).

    ``html`` is a full exam page (template for form/table discovery);
    pass the previous call's ViewState back in -- fragments carry no form.
    """
    form = _exam_form(html)
    table_id = _exam_table_id(html)
    marker = next(
        (n for n in form.field_names() if n.endswith("_SUBMIT")),
        f"{form.id}_SUBMIT" if form.id else "exam_SUBMIT",
    )
    data = form.as_data()
    data.update(
        page_payload(
            table_id,
            view_state=view_state or form_view_state(form, McqTestError),
            form_marker=marker,
            first=first,
            rows=rows,
            events=True,
            encode_feature=True,
        )
    )
    fragment, new_view_state = post_page(
        client,
        form.action or EXAM_PATH,
        data,
        table_id=table_id,
        error=McqTestError,
        what="exam page",
    )
    return fragment or html, new_view_state


def _post_pf(client, form: Form, data: dict, action, what: str, view_state: str) -> str:
    data.update(action.ajax_fields())
    data["jakarta.faces.ViewState"] = view_state
    return nav.check_response(
        client.post(form.action or EXAM_PATH, data=data), what, McqTestError
    )


def _fragment_of(resp: str) -> str:
    try:
        return "\n".join(partial_updates(resp).values())
    except PartialResponseError:
        return resp


def submit_exam_end(
    client: httpx.Client, html: str, *, view_state: str | None = None
) -> str:
    """End confirm: End Test menu -> SUBMIT -> Proceed (PF) -> Yes.

    Every control is discovered (menuitem link, Proceed button, confirm
    field, Yes button in the Proceed response). Thread the ViewState
    returned by ``page_exam`` through ``view_state``.
    """
    form = _exam_form(html)
    vs = view_state or form_view_state(form, McqTestError)
    confirm_field = next(
        (n for n in form.field_names() if "confirm" in n.lower()), None
    )
    if confirm_field is None:
        raise McqTestError("end-confirm text field not found on exam page")
    root = parse_html(html)
    end_item = first(
        root,
        lambda n: n.tag == "a" and control_text(n) == "End Test",
    )
    if end_item is not None:
        open_action = parse_pf_ab(end_item.attrs.get("onclick", ""))
        if open_action is not None:
            data = form.as_data()
            resp = _post_pf(client, form, data, open_action, "open end confirm", vs)
            _check_too_early(resp)
            vs = viewstate_of_partial(resp, vs)
    proceed = find_button(root, "Proceed")
    if proceed is None:
        raise McqTestError("end-confirm Proceed button not found")
    proceed_id = node_id(proceed) or ""
    action = parse_pf_ab(proceed.attrs.get("onclick", ""))
    if action is None:
        raise McqTestError(
            "Proceed button has no discoverable PrimeFaces action -- "
            "probe the live page before trusting this flow"
        )
    data = form.as_data()
    data[confirm_field] = SUBMIT_CONFIRM
    data[proceed_id] = proceed_id
    resp = _post_pf(client, form, data, action, "MCQ end confirm", vs)
    _check_too_early(resp)
    fragment = _fragment_of(resp)
    yes = find_button(parse_html(fragment), "Yes")
    if yes is None:
        raise McqTestError(
            "end confirm did not render a Yes button "
            f"(response starts: {html_to_text(resp)[:120]!r}) -- not guessing"
        )
    yes_id = node_id(yes) or ""
    # Final submit is a plain (non-Ajax) form post. Browser semantics:
    # only the clicked submit button rides along -- sending every button
    # queues unwanted JSF actions and the server 404s (verified live).
    # The button's submitted value is its ``value`` attr ("Yes"), not its id.
    data2 = {
        name: value
        for name, value in form.as_data().items()
        if name == "jakarta.faces.ViewState" or name.endswith("_SUBMIT")
    }
    data2[confirm_field] = SUBMIT_CONFIRM
    data2[yes_id] = yes.attrs.get("value") or yes_id
    data2["jakarta.faces.ViewState"] = viewstate_of_partial(resp, vs)
    result = nav.check_response(
        client.post(form.action or EXAM_PATH, data=data2),
        "MCQ submit",
        McqTestError,
    )
    _check_too_early(result)
    low = result.lower()
    if "not answered some questions" in low or "you have not answered" in low:
        raise McqTestError("MCQ submit: unanswered questions remain")
    return result
