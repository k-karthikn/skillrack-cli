"""Shared PrimeFaces payload helpers for Save/Run/poll posts."""

from __future__ import annotations

import httpx

from .. import problems
from .models import Editor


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
    return problems.check_response(
        client.post(problems.CODE_PROGRAM_PATH, data=data), what
    )
