"""Shared PrimeFaces payload helpers for Save/Run/poll posts."""

from __future__ import annotations

import httpx

from .. import problems
from ..partial import PartialResponseError, viewstate_of_partial
from .models import Editor, SolverError


def pf_list(value: str) -> str:
    """PrimeFaces joins execute/render ids with SPACES, not commas.

    Verified live 2026-12-13 (browser capture): a comma-joined value is
    treated as one bogus component id and the action silently no-ops.
    """
    return " ".join(value.replace(",", " ").split())


def form_values(editor: Editor, overrides: dict[str, str]) -> dict[str, str]:
    """Whole-form field set the way PrimeFaces serializes it (no buttons
    except the clicked one, which the caller adds via overrides)."""
    data = {
        name: value
        for name, value in editor.form_fields.items()
        if name == "jakarta.faces.ViewState" or name.endswith("_SUBMIT")
    }
    data.update(overrides)
    data["jakarta.faces.ViewState"] = editor.view_state
    return data


def post_partial(client: httpx.Client, editor: Editor, data: dict, what: str) -> str:
    # Tutor editors live on tutorprogram.xhtml, CODETRACK editors on
    # codeprogram.xhtml -- posting to the wrong one view-expires.
    return problems.check_response(
        client.post(editor.action or problems.CODE_PROGRAM_PATH, data=data), what
    )


def post_snapshot(
    client: httpx.Client, editor: Editor, code: str, language: str | None = None
) -> None:
    """Fire the snapshot poll so the server stores txtCode before Save/Run
    (free editors evaluate the snapshot; without it Run renders empty)."""
    if not editor.snapshot_poll:
        return
    code_field = editor.code_field or "txtCode"
    data = form_values(
        editor,
        {
            code_field: code,
            "langs_input": language or editor.selected_language or "",
            editor.snapshot_poll: editor.snapshot_poll,
        },
    )
    data.update(
        {
            "jakarta.faces.partial.ajax": "true",
            "jakarta.faces.source": editor.snapshot_poll,
            "jakarta.faces.partial.execute": pf_list(
                editor.snapshot_execute or f"{code_field} {editor.snapshot_poll}"
            ),
            "jakarta.faces.partial.render": pf_list(
                editor.snapshot_render or f"{code_field} srmsg"
            ),
        }
    )
    xml_text = post_partial(client, editor, data, "snapshot")
    try:
        editor.view_state = viewstate_of_partial(xml_text, editor.view_state)
    except PartialResponseError as exc:
        raise SolverError(str(exc)) from exc
