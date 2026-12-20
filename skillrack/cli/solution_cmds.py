"""problems solution command: print the editor's View Solution code."""

from __future__ import annotations

import argparse

from .. import solver
from ..watch import watch_session
from .context import open_editor_guarded, require_client
from .watch_mirror_cmds import mirror_after


def cmd_problems_solution(args: argparse.Namespace) -> int:
    with watch_session(require_client() if args.watch else None,
                       enabled=args.watch,
                       shot_dir=args.watch_dir) as watcher:
        code = _solution_inner(args)
        mirror_after(
            watcher, level=args.level, category=args.category, track=args.track,
            set_index=args.set_index, problem_index=args.problem,
            program_id=args.program_id, editor=True,
        )
        return code


def _solution_inner(args: argparse.Namespace) -> int:
    _client, editor, code = open_editor_guarded(require_client, args)
    if code:
        return code

    if not editor.solutions:
        print("no solution rendered on this editor page")
        return 1
    filtered = solver.solutions_for(editor, args.lang)
    if not filtered:
        print(f"no solution for language {args.lang!r} "
              f"(available: {', '.join(editor.solutions)})")
        return 1
    for label, code in filtered.items():
        print(f"--- {label} ---")
        print(code)
    return 0
