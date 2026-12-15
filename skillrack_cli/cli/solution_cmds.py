"""problems solution command: print the editor's View Solution code."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import httpx

from .. import problems, session, solver
from ..watch import watch_session
from .captcha_prompt import prompt_for_captcha
from .watch_mirror_cmds import mirror_after
from .context import fail, require_client
from .solver_cmds import _resolve_language


def cmd_problems_solution(args: argparse.Namespace) -> int:
    with watch_session(require_client(), enabled=args.watch,
                       shot_dir=args.watch_dir) as watcher:
        code = _solution_inner(args)
        mirror_after(
            watcher, level=args.level, category=args.category, track=args.track,
            set_index=args.set_index, problem_index=args.problem,
            program_id=args.program_id, editor=True,
        )
        return code


def _solution_inner(args: argparse.Namespace) -> int:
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

    if not editor.solutions:
        print("no solution rendered on this editor page")
        return 1
    wanted = None
    if args.lang:
        value = _resolve_language(editor, args.lang)
        label = next(
            (l.label for l in editor.languages if l.value == value), None
        )
        # Editor labels look like "C ( gcc 8.x)"; solution keys are "C".
        wanted = (label or args.lang).split()[0].lower()
    printed = False
    for label, code in editor.solutions.items():
        if wanted and label.lower() != wanted:
            continue
        print(f"--- {label} ---")
        print(code)
        printed = True
    if not printed:
        print(f"no solution for language {args.lang!r} "
              f"(available: {', '.join(editor.solutions)})")
        return 1
    return 0
