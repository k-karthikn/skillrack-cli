"""problems solve command: captcha -> editor -> Save/Run."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import httpx

from .. import problems, session, solver
from ..watch import watch_session
from .captcha_prompt import prompt_for_captcha
from .watch_mirror_cmds import _final_button, mirror_after
from .context import fail, require_client


def _read_text(args, literal: str | None, file_arg: str | None, what: str) -> str:
    if file_arg:
        return Path(file_arg).read_text(encoding="utf-8")
    if literal is not None:
        return literal
    raise ValueError(f"give --{what} or --{what}-file")


def _resolve_language(editor: solver.Editor, lang: str | None) -> str | None:
    if lang is None:
        return editor.selected_language
    for option in editor.languages:
        if lang == option.value or lang.lower() == option.label.lower():
            return option.value
    for option in editor.languages:
        if option.label.lower().startswith(lang.lower()):
            return option.value
    return lang  # pass through; server will reject if invalid


def cmd_problems_solve(args: argparse.Namespace) -> int:
    with watch_session(require_client(), enabled=args.watch,
                       shot_dir=args.watch_dir) as watcher:
        if watcher is not None:
            # Live-mirror BEFORE the run: afterwards a solved problem has
            # left the list and its button can no longer be found.
            final = None
            try:
                client = require_client()
                if client is not None:
                    final = _final_button(
                        client, level=args.level, category=args.category,
                        track=args.track, set_index=args.set_index,
                        problem_index=args.problem,
                        program_id=args.program_id)
            except Exception as exc:
                print(f"watch: cannot resolve problem button: {exc}",
                      file=sys.stderr)
            if final:
                mirror_after(
                    watcher, level=args.level, category=args.category,
                    track=args.track, set_index=args.set_index,
                    problem_index=args.problem, program_id=args.program_id,
                    editor=True, final_button_id=final)
        return _solve_inner(args)


def _solve_inner(args: argparse.Namespace) -> int:
    client = require_client()
    if client is None:
        return fail("not logged in -- run 'login' first")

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
            captcha_prompt=prompt_for_captcha,
            captcha_out=args.captcha_out,
            captcha_dir=getattr(args, "captcha_dir", None),
        )
    except httpx.HTTPError as exc:
        return fail(f"network error: {exc}")
    except (solver.SolverError, problems.ProblemsError, session.AuthError) as exc:
        return fail(str(exc))
    session.save_cookies(client)

    print(f"editor: {editor.kind} (languages: "
          f"{', '.join(f'{l.label}={l.value}' for l in editor.languages) or 'none'})")
    if editor.kind == "multifib":
        print(f"blanks ({len(editor.blank_fields)}):")
        print(editor.initial_code)
    else:
        print("initial code:")
        print(editor.initial_code[:2000])

    language = _resolve_language(editor, args.lang)
    try:
        custom = None
        if args.custom_input is not None or args.custom_input_file \
                or args.custom_expected is not None or args.custom_expected_file:
            custom = (
                _read_text(args, args.custom_input, args.custom_input_file, "custom-input"),
                _read_text(args, args.custom_expected, args.custom_expected_file, "custom-expected"),
            )
        code = None
        blanks = None
        if args.file or args.code is not None:
            code = _read_text(args, args.code, args.file, "code") if args.file \
                else args.code
        if args.blanks_file:
            blanks = json.loads(Path(args.blanks_file).read_text(encoding="utf-8"))
        elif args.blanks is not None:
            blanks = args.blanks.split(",")
    except (OSError, ValueError) as exc:
        return fail(str(exc), 2)

    try:
        if args.save_only:
            text = solver.save_solution(client, editor, code or "", language)
            session.save_cookies(client)
            print(text or "saved")
            return 0 if "Saved" in text else 1
        result = solver.run_solution(
            client, editor, code=code, blanks=blanks, language=language,
            custom=custom, timeout_s=args.timeout,
        )
    except httpx.HTTPError as exc:
        return fail(f"network error: {exc}")
    except (solver.SolverError, problems.ProblemsError, session.AuthError) as exc:
        return fail(str(exc))
    session.save_cookies(client)
    print(result.text or "(no result text)")
    if result.success is None:
        return fail("run did not reach a terminal result (timeout?)")
    return 0 if result.success else 1
