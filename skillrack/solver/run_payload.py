"""Run/poll payload builders and partial-state helpers."""

from __future__ import annotations

import re

import httpx

from ..partial import (
    PartialResponseError,
    partial_updates,
    result_text,
    viewstate_of_partial,
)
from .models import Editor, SolverError
from .payload import form_values, post_partial

TEXTAREA_NAME_RE = re.compile(r'<textarea[^>]+name="([^"]+)"')


def parse_updates(xml_text: str) -> dict[str, str]:
    try:
        return partial_updates(xml_text)
    except PartialResponseError as exc:
        raise SolverError(str(exc)) from exc


def apply_view_state(editor: Editor, xml_text: str) -> None:
    try:
        editor.view_state = viewstate_of_partial(xml_text, editor.view_state)
    except PartialResponseError as exc:
        raise SolverError(str(exc)) from exc


def toggle_custom(client: httpx.Client, editor: Editor) -> tuple[str, str]:
    """Enable the custom-test panel; return (input_field, expected_field)."""
    if not editor.custom_toggle:
        raise SolverError("this editor has no custom-test toggle")
    # Whole-form serialization (ViewState + submit markers) like every
    # other partial post; the submit marker is discovered, not hardcoded.
    data = form_values(editor, {editor.custom_toggle + "_input": "on"})
    data.update(
        {
            "jakarta.faces.partial.ajax": "true",
            "jakarta.faces.source": editor.custom_toggle,
            "jakarta.faces.partial.execute": editor.custom_toggle,
            "jakarta.faces.partial.render": "customtcpanel",
        }
    )
    xml_text = post_partial(client, editor, data, "custom toggle")
    apply_view_state(editor, xml_text)
    panel = parse_updates(xml_text).get("customtcpanel", "")
    names = TEXTAREA_NAME_RE.findall(panel)
    if len(names) < 2:
        raise SolverError("custom-test panel did not render input/output fields")
    return names[0], names[1]


def run_overrides(
    client: httpx.Client,
    editor: Editor,
    *,
    code: str | None,
    blanks: list[str] | None,
    language: str | None,
    custom: tuple[str, str] | None,
) -> dict[str, str]:
    overrides: dict[str, str] = {
        editor.run_button: editor.run_button,
        "langs_input": language or editor.selected_language or "",
    }
    if editor.kind == "free":
        overrides[editor.code_field or "txtCode"] = code or ""
    else:
        overrides.update(dict(zip(editor.blank_fields, blanks or [], strict=True)))
    if custom is not None:
        in_field, out_field = toggle_custom(client, editor)
        overrides["customtc_input"] = "on"
        overrides[in_field] = custom[0]
        overrides[out_field] = custom[1]
    return overrides


def post_run(
    client: httpx.Client,
    editor: Editor,
    overrides: dict[str, str],
    *,
    source: str,
    execute: str,
    render: str,
    what: str,
) -> tuple[str, str]:
    data = form_values(editor, overrides)
    data.update(
        {
            "jakarta.faces.partial.ajax": "true",
            "jakarta.faces.source": source,
            "jakarta.faces.partial.execute": execute,
            "jakarta.faces.partial.render": render,
        }
    )
    xml_text = post_partial(client, editor, data, what)
    apply_view_state(editor, xml_text)
    return xml_text, result_text(parse_updates(xml_text))
