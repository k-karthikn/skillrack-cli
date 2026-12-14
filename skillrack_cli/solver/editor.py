"""Editor page parser -- discovers either editor shape from the DOM.

Two shapes exist (verified live 2026-12-13, see docs/02-problems.md):

* ``free``: hidden ``txtCode`` textarea + Ace editor, Save/Run buttons.
* ``multifib``: fill-in-the-blanks -- ``<pre>`` fragments interleaved
  with small text inputs inside ``#multifibpanel``, Run button only.

Ids differ per track (``j_id_bf``/``j_id_bg`` vs ``j_id_bj`` ...), so
buttons are found by visible label and fields by structure, never
hardcoded. Body extraction lives in ``editor_parts``.
"""

from __future__ import annotations

import re

from ..htmlutil import iter_nodes, parse_html, text_of
from ..session import find_form_with_field
from .editor_parts import find_txtcode, multifib_template, snapshot_config
from .models import Editor, Language, SolverError


def _inner_text(node) -> str:
    """All text under a node (text_of() skips buttons, so it can't be reused)."""
    parts: list[str] = []

    def walk(current) -> None:
        for child in current.children:
            if isinstance(child, str):
                parts.append(child)
            elif child.tag not in {"script", "style"}:
                walk(child)

    walk(node)
    return " ".join(" ".join(parts).split())


def _button_by_label(root, form_id: str, label: str):
    """(id, execute, render) for a button by visible label, or Nones."""
    form = next(
        (n for n in iter_nodes(root) if n.tag == "form" and n.attrs.get("id") == form_id),
        None,
    )
    if form is None:
        return None, None, None
    for node in iter_nodes(form):
        if node.tag == "button" and _inner_text(node).lower() == label.lower():
            button_id = node.attrs.get("id") or node.attrs.get("name")
            onclick = node.attrs.get("onclick", "")
            exec_m = re.search(r'\bp:"([^"]*)"', onclick)
            rend_m = re.search(r'\bu:"([^"]*)"', onclick)
            return (
                button_id,
                exec_m.group(1) if exec_m else None,
                rend_m.group(1) if rend_m else None,
            )
    return None, None, None


def _languages(root) -> tuple[list[Language], str | None]:
    select = next(
        (
            n
            for n in iter_nodes(root)
            if n.tag == "select"
            and (n.attrs.get("id") == "langs_input" or n.attrs.get("name") == "langs_input")
        ),
        None,
    )
    if select is None:
        return [], None
    languages: list[Language] = []
    selected: str | None = None
    for node in iter_nodes(select):
        if node.tag != "option":
            continue
        value = node.attrs.get("value", "")
        languages.append(Language(value=value, label=text_of(node)))
        if "selected" in node.attrs:
            selected = value
    if selected is None and languages:
        selected = languages[0].value
    return languages, selected


def _solutions(root) -> dict[str, str]:
    """Per-language solution code from #solndiv (View Solution panel)."""
    panel = next(
        (n for n in iter_nodes(root) if n.attrs.get("id") == "solndiv"), None
    )
    if panel is None:
        return {}
    found: dict[str, str] = {}
    for node in iter_nodes(panel):
        node_id = node.attrs.get("id", "")
        if node.tag == "div" and node_id.startswith("soln") and node_id != "solndiv":
            code_node = next(
                (n for n in iter_nodes(node) if n.tag in {"pre", "code"}), None
            )
            target = code_node or node
            parts: list[str] = []

            def walk(current) -> None:
                for child in current.children:
                    if isinstance(child, str):
                        parts.append(child)
                    else:
                        walk(child)

            walk(target)
            code = "".join(parts).strip()
            if code:
                found[node_id[4:]] = code
    return found


def parse_editor(html: str) -> Editor:
    form = find_form_with_field(html, "langs_input") or find_form_with_field(
        html, "jakarta.faces.ViewState"
    )
    if form is None or "capval" in form.field_names():
        raise SolverError("not an editor page (captcha not accepted?)")
    fields = dict(form.fields)
    snap = snapshot_config(html)
    root = parse_html(html)
    languages, selected = _languages(root)
    run_button, run_execute, run_render = _button_by_label(root, form.id, "Run")
    save_button, save_execute, _sr = _button_by_label(root, form.id, "Save")
    common = dict(
        view_state=fields.get("jakarta.faces.ViewState", ""),
        action=form.action or "",
        languages=languages,
        selected_language=selected,
        save_button=save_button,
        run_button=run_button,
        custom_toggle="customtc" if "customtc_input" in form.field_names() else None,
        run_execute=run_execute,
        run_render=run_render,
        save_execute=save_execute,
        form_fields=fields,
        snapshot_poll=snap[0] if snap else None,
        snapshot_execute=snap[1] if snap else None,
        snapshot_render=snap[2] if snap else None,
        solutions=_solutions(root),
    )

    code = find_txtcode(html)
    if "txtCode" in form.field_names() or code is not None:
        return Editor(
            kind="free", code_field="txtCode", initial_code=code or "", **common
        )

    template, blanks = multifib_template(root)
    if not blanks:
        raise SolverError("editor page has neither txtCode nor blank fields")
    return Editor(
        kind="multifib", initial_code=template, blank_fields=blanks, **common
    )
