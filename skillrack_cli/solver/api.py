"""Shared Ajax helpers + custom toggle + Save (Run lives in run.py).

PrimeFaces serializes the *whole* form on every partial post -- the
Run and poll requests both carry langs/blanks/custom fields. Sending
only ViewState+SUBMIT made the server silently drop the action
(only a ViewState update came back; verified live 2026-12-13).
"""

from __future__ import annotations

import re

import httpx

from .. import problems
from .ajax import partial_updates, result_text, viewstate_of_partial
from .entry import open_editor
from .models import Editor, SolverError
from .payload import form_values, pf_list, post_partial, post_snapshot
from .run import run_solution, toggle_custom

# Back-compat aliases (probes/tests used sapi._form_values etc.).
_form_values = form_values
_pf_list = pf_list
_post_partial = post_partial


def save_solution(
    client: httpx.Client, editor: Editor, code: str, language: str | None = None
) -> str:
    """Ajax Save (free editors only). Returns the server's message text."""
    if editor.kind != "free" or not editor.save_button:
        raise SolverError("this editor has no Save button")
    post_snapshot(client, editor, code, language)
    data = form_values(
        editor,
        {
            editor.save_button: editor.save_button,
            "txtCode": code,
            "langs_input": language or editor.selected_language or "",
        },
    )
    data.update(
        {
            "jakarta.faces.partial.ajax": "true",
            "jakarta.faces.source": editor.save_button,
            "jakarta.faces.partial.execute": pf_list(
                editor.save_execute or f"txtCode {editor.save_button}"
            ),
            "jakarta.faces.partial.render": "srmsg",
        }
    )
    xml_text = post_partial(client, editor, data, "save")
    editor.view_state = viewstate_of_partial(xml_text, editor.view_state)
    return result_text(partial_updates(xml_text))


__all__ = ["open_editor", "run_solution", "save_solution", "toggle_custom"]
