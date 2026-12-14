"""problems editor command: read-only editor info (opens editor only)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import httpx

from .. import problems, session, solver
from .context import fail, require_client


def cmd_problems_editor(args: argparse.Namespace) -> int:
    client = require_client()
    if client is None:
        return fail("not logged in -- run 'login' first")

    def captcha_prompt(png: bytes) -> int | None:
        if args.captcha_out:
            Path(args.captcha_out).write_bytes(png)
            print(f"captcha image saved to {args.captcha_out}", file=sys.stderr)
        if not sys.stdin.isatty():
            return None
        raw = input("captcha answer: ").strip()
        return int(raw) if raw.lstrip("-").isdigit() else None

    try:
        editor = solver.open_editor(
            client,
            args.level,
            args.category,
            args.track,
            args.set_index,
            problem_index=args.problem,
            program_id=args.program_id,
            captcha_answer=args.captcha,
            captcha_prompt=captcha_prompt,
        )
    except httpx.HTTPError as exc:
        return fail(f"network error: {exc}")
    except (solver.SolverError, problems.ProblemsError, session.AuthError) as exc:
        return fail(str(exc))
    session.save_cookies(client)
    print(f"kind: {editor.kind}")
    langs = ", ".join(
        f"{l.label}={l.value}" + (" (selected)" if l.value == editor.selected_language else "")
        for l in editor.languages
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
