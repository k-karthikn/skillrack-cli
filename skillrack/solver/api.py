"""Shared Ajax helpers + custom toggle + Save (Run lives in run.py).

PrimeFaces serializes the *whole* form on every partial post -- the
Run and poll requests both carry langs/blanks/custom fields. Sending
only ViewState+SUBMIT made the server silently drop the action
(only a ViewState update came back; verified live 2026-12-13).
"""

from __future__ import annotations

import httpx

from ..partial import (
    PartialResponseError,
    partial_updates,
    result_text,
    viewstate_of_partial,
)
from .entry import open_editor
from .models import Editor, SolverError
from .payload import form_values, pf_list, post_partial, post_snapshot
from .run import run_solution
from .run_payload import toggle_custom


def save_solution(
    client: httpx.Client, editor: Editor, code: str, language: str | None = None
) -> str:
    """Ajax Save (free editors only). Returns the server's message text."""
    if editor.kind != "free" or not editor.save_button:
        raise SolverError("this editor has no Save button")
    post_snapshot(client, editor, code, language)
    code_field = editor.code_field or "txtCode"
    data = form_values(
        editor,
        {
            editor.save_button: editor.save_button,
            code_field: code,
            "langs_input": language or editor.selected_language or "",
        },
    )
    data.update(
        {
            "jakarta.faces.partial.ajax": "true",
            "jakarta.faces.source": editor.save_button,
            "jakarta.faces.partial.execute": pf_list(
                editor.save_execute or f"{code_field} {editor.save_button}"
            ),
            "jakarta.faces.partial.render": "srmsg",
        }
    )
    xml_text = post_partial(client, editor, data, "save")
    try:
        editor.view_state = viewstate_of_partial(xml_text, editor.view_state)
        updates = partial_updates(xml_text)
    except PartialResponseError as exc:
        raise SolverError(str(exc)) from exc
    return result_text(updates)


def resolve_language(editor: Editor, lang: str | None = None) -> str:
    """Resolve a language hint (value, label, or label prefix) to its value.

    ``None`` keeps the editor's selected language. Raises ``SolverError``
    listing available languages when nothing matches -- language values
    are page-specific, so callers should pass labels, never raw values.
    """
    if not lang:
        return editor.selected_language or ""
    for option in editor.languages:
        if (
            lang == option.value
            or lang.lower() == option.label.lower()
            or option.label.lower().startswith(lang.lower())
        ):
            return option.value
    available = (
        ", ".join(f"{opt.label} ({opt.value})" for opt in editor.languages) or "none"
    )
    raise SolverError(f"unknown language {lang!r} (available: {available})")


def solutions_for(editor: Editor, lang: str | None = None) -> dict[str, str]:
    """``editor.solutions`` filtered by a language hint (value/label/prefix)."""
    if not lang:
        return dict(editor.solutions)
    try:
        value = resolve_language(editor, lang)
    except SolverError:
        return {}
    label = next((opt.label for opt in editor.languages if opt.value == value), None)
    wanted = (label or lang).split()[0].lower()  # labels: "C ( gcc 8.x)"; keys: "C"
    return {k: v for k, v in editor.solutions.items() if k.lower() == wanted}


def view_solution(
    client: httpx.Client,
    level: int,
    category: int,
    track: int,
    set_index: int,
    *,
    problem_index: int | None = None,
    program_id: int | None = None,
    lang: str | None = None,
    captcha_answer: str | None = None,
    captcha_prompt=None,
    captcha_out: str | None = None,
    captcha_dir: str | None = None,
) -> dict[str, str]:
    """Open the editor (saves/runs nothing); return its View Solution code.

    Empty dict when the page renders no solution for this problem/track.
    Caution: viewing official solutions on unsolved problems may cost
    points on the site -- use on solved problems or test accounts only.
    """
    editor = open_editor(
        client,
        level,
        category,
        track,
        set_index,
        problem_index=problem_index,
        program_id=program_id,
        captcha_answer=captcha_answer,
        captcha_prompt=captcha_prompt,
        captcha_out=captcha_out,
        captcha_dir=captcha_dir,
    )
    return solutions_for(editor, lang)


__all__ = [
    "open_editor",
    "resolve_language",
    "run_solution",
    "save_solution",
    "solutions_for",
    "toggle_custom",
    "view_solution",
]
