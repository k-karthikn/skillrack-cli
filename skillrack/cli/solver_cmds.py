"""problems solve command: captcha -> editor -> Save/Run."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import httpx

from .. import problems, session, solver
from ..site_mirror import final_button
from ..watch import watch_session
from .context import fail, open_editor_guarded, require_client, save_session
from .watch_mirror_cmds import mirror_after


def _read_text(literal: str | None, file_arg: str | None, what: str) -> str:
    if file_arg:
        return Path(file_arg).read_text(encoding="utf-8")
    if literal is not None:
        return literal
    raise ValueError(f"give --{what} or --{what}-file")


def resolve_language(editor: solver.Editor, lang: str | None) -> str | None:
    if lang is None:
        return editor.selected_language
    try:
        return solver.resolve_language(editor, lang)
    except solver.SolverError:
        return lang  # pass through; server will reject if invalid


def cmd_problems_solve(args: argparse.Namespace) -> int:
    # Only establish the session when the mirror is actually requested;
    # watch_session ignores the client otherwise.
    with watch_session(
        require_client() if args.watch else None,
        enabled=args.watch,
        shot_dir=args.watch_dir,
    ) as watcher:
        if watcher is not None:
            # Live-mirror BEFORE the run: afterwards a solved problem has
            # left the list and its button can no longer be found.
            final = None
            try:
                client = require_client()
                if client is not None:
                    final = final_button(
                        client,
                        level=args.level,
                        category=args.category,
                        track=args.track,
                        set_index=args.set_index,
                        problem_index=args.problem,
                        program_id=args.program_id,
                    )
            except (
                httpx.HTTPError,
                problems.ProblemsError,
                session.AuthError,
                ValueError,
            ) as exc:
                print(f"watch: cannot resolve problem button: {exc}", file=sys.stderr)
            if final:
                mirror_after(
                    watcher,
                    level=args.level,
                    category=args.category,
                    track=args.track,
                    set_index=args.set_index,
                    problem_index=args.problem,
                    program_id=args.program_id,
                    editor=True,
                    final_button_id=final,
                )
        return solve_inner(args)


def print_editor(editor: solver.Editor) -> None:
    print(
        f"editor: {editor.kind} (languages: "
        f"{', '.join(f'{o.label}={o.value}' for o in editor.languages) or 'none'})"
    )
    if editor.kind == "multifib":
        print(f"blanks ({len(editor.blank_fields)}):")
        print(editor.initial_code)
    else:
        print("initial code:")
        print(editor.initial_code[:2000])


def read_inputs(args: argparse.Namespace):
    try:
        custom = None
        if (
            args.custom_input is not None
            or args.custom_input_file
            or args.custom_expected is not None
            or args.custom_expected_file
        ):
            custom = (
                _read_text(args.custom_input, args.custom_input_file, "custom-input"),
                _read_text(
                    args.custom_expected, args.custom_expected_file, "custom-expected"
                ),
            )
        code = None
        blanks = None
        if args.file or args.code is not None:
            code = _read_text(args.code, args.file, "code") if args.file else args.code
        if args.blanks_file:
            blanks = json.loads(Path(args.blanks_file).read_text(encoding="utf-8"))
        elif args.blanks is not None:
            blanks = args.blanks.split(",")
    except (OSError, ValueError) as exc:
        fail(str(exc), 2)
        return None
    return custom, code, blanks


def submit(
    client,
    editor: solver.Editor,
    args: argparse.Namespace,
    *,
    language: str | None,
    inputs,
) -> int:
    custom, code, blanks = inputs
    if args.save_only and not code:
        return fail("save needs code: pass --code or --file", 2)
    try:
        if args.save_only:
            text = solver.save_solution(client, editor, code, language)
            save_session(client)
            print(text or "saved")
            return 0 if "Saved" in text else 1
        result = solver.run_solution(
            client,
            editor,
            code=code,
            blanks=blanks,
            language=language,
            custom=custom,
            timeout_s=args.timeout,
        )
    except httpx.HTTPError as exc:
        return fail(f"network error: {exc}")
    except (solver.SolverError, problems.ProblemsError, session.AuthError) as exc:
        return fail(str(exc))
    save_session(client)
    print(result.text or "(no result text)")
    if result.success is None:
        return fail("run did not reach a terminal result (timeout?)")
    return 0 if result.success else 1


def solve_inner(args: argparse.Namespace, opener=None) -> int:
    # Validate local inputs (files/JSON) before opening the editor, so a
    # bad --code-file/--blanks-file fails without any site interaction.
    inputs = read_inputs(args)
    if inputs is None:
        return 2
    client, editor, code = open_editor_guarded(require_client, args, opener=opener)
    if code:
        return code
    print_editor(editor)
    language = resolve_language(editor, args.lang)
    return submit(client, editor, args, language=language, inputs=inputs)
