"""problems editor command: read-only editor info (opens editor only)."""

from __future__ import annotations

import argparse

from .context import open_editor_guarded, require_client


def cmd_problems_editor(args: argparse.Namespace) -> int:
    _client, editor, code = open_editor_guarded(require_client, args)
    if code:
        return code
    print(f"kind: {editor.kind}")
    langs = ", ".join(
        f"{option.label}={option.value}"
        + (" (selected)" if option.value == editor.selected_language else "")
        for option in editor.languages
    )
    print(f"languages: {langs or 'none'}")
    print(f"run: {editor.run_button}  save: {editor.save_button}  "
          f"snapshot: {editor.snapshot_poll}  custom: {editor.custom_toggle}")
    if editor.kind == "multifib":
        print(f"blanks: {editor.blank_fields}")
    print("initial_code:")
    print(editor.initial_code)
    if editor.solutions:
        print(f"solutions available for: {', '.join(editor.solutions)} "
              "(use `problems solution` only for already-solved problems)")
    return 0
