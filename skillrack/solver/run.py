"""Run + result poll (browser-exact payloads, captured 2026-12-13)."""

from __future__ import annotations

import re
import time
from collections.abc import Callable

import httpx

from ..partial import (
    find_poll_id,
    is_success,
    is_terminal,
    partial_updates,
    result_text,
    viewstate_of_partial,
)
from .models import Editor, RunResult, SolverError
from .payload import form_values, pf_list, post_partial, post_snapshot

TEXTAREA_NAME_RE = re.compile(r'<textarea[^>]+name="([^"]+)"')


def toggle_custom(client: httpx.Client, editor: Editor) -> tuple[str, str]:
    """Enable the custom-test panel; return (input_field, expected_field)."""
    if not editor.custom_toggle:
        raise SolverError("this editor has no custom-test toggle")
    data = {
        "jakarta.faces.partial.ajax": "true",
        "jakarta.faces.source": editor.custom_toggle,
        "jakarta.faces.partial.execute": editor.custom_toggle,
        "jakarta.faces.partial.render": "customtcpanel",
        editor.custom_toggle + "_input": "on",
        "code_SUBMIT": "1",
        "jakarta.faces.ViewState": editor.view_state,
    }
    xml_text = post_partial(client, editor, data, "custom toggle")
    editor.view_state = viewstate_of_partial(xml_text, editor.view_state)
    panel = partial_updates(xml_text).get("customtcpanel", "")
    names = TEXTAREA_NAME_RE.findall(panel)
    if len(names) < 2:
        raise SolverError("custom-test panel did not render input/output fields")
    return names[0], names[1]


def run_solution(
    client: httpx.Client,
    editor: Editor,
    *,
    code: str | None = None,
    blanks: list[str] | None = None,
    language: str | None = None,
    custom: tuple[str, str] | None = None,
    timeout_s: float = 180.0,
    poll_interval_s: float = 5.0,
    sleep: Callable[[float], None] = time.sleep,
) -> RunResult:
    """Run code/blanks (custom test if given, else real evaluation).

    WARNING: a successful *real* run marks the problem solved.
    """
    if not editor.run_button:
        raise SolverError("editor has no Run button")
    if editor.kind == "free" and code is None:
        raise SolverError("free editor run needs code=")
    if editor.kind == "multifib" and (
        blanks is None or len(blanks) != len(editor.blank_fields)
    ):
        raise SolverError(
            f"multifib run needs {len(editor.blank_fields)} blanks "
            f"(got {0 if blanks is None else len(blanks)})"
        )

    overrides: dict[str, str] = {
        editor.run_button: editor.run_button,
        "langs_input": language or editor.selected_language or "",
    }
    if editor.kind == "free":
        overrides["txtCode"] = code or ""
    else:
        overrides.update(dict(zip(editor.blank_fields, blanks or [])))
    if custom is not None:
        in_field, out_field = toggle_custom(client, editor)
        overrides["customtc_input"] = "on"
        overrides[in_field] = custom[0]
        overrides[out_field] = custom[1]

    if editor.kind == "free":
        post_snapshot(client, editor, code or "", language)
    data = form_values(editor, overrides)
    data.update(
        {
            "jakarta.faces.partial.ajax": "true",
            "jakarta.faces.source": editor.run_button,
            "jakarta.faces.partial.execute": pf_list(
                editor.run_execute or f"codeeditorpanel,{editor.run_button}"
            ),
            "jakarta.faces.partial.render": pf_list(
                editor.run_render or "progresspanel,srmsg"
            ),
        }
    )
    xml_text = post_partial(client, editor, data, "run")
    editor.view_state = viewstate_of_partial(xml_text, editor.view_state)
    text = result_text(partial_updates(xml_text))
    if is_terminal(text):
        return RunResult(text, is_success(text), custom=custom is not None)

    poll_id = find_poll_id(xml_text) or "j_id_9c"
    polls = 0
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        sleep(poll_interval_s)
        poll_overrides = dict(overrides)
        poll_overrides[poll_id] = poll_id
        poll_data = form_values(editor, poll_overrides)
        poll_data.update(
            {
                "jakarta.faces.partial.ajax": "true",
                "jakarta.faces.source": poll_id,
                "jakarta.faces.partial.execute": poll_id,
                "jakarta.faces.partial.render": "progresspanel hintsoln",
            }
        )
        xml_text = post_partial(client, editor, poll_data, "run poll")
        editor.view_state = viewstate_of_partial(xml_text, editor.view_state)
        polls += 1
        text = result_text(partial_updates(xml_text))
        if is_terminal(text):
            return RunResult(
                text, is_success(text), custom=custom is not None, polls=polls
            )
    return RunResult(text, None, custom=custom is not None, polls=polls)
