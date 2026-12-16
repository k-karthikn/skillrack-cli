"""problems units command: harvest a completed chapter's unit solutions."""

from __future__ import annotations

import argparse

from ..problems.learn_harvest import harvest_completed
from .context import guarded


def cmd_problems_units(args: argparse.Namespace) -> int:
    outcome, code = guarded(
        lambda c: harvest_completed(c, args.category, args.track, args.set_index)
    )
    if code:
        return code
    chapter, units = outcome
    print(f"{chapter.title} [{chapter.status}] — {len(units)} units")
    for unit in units:
        print(f"\n### {unit.label}")
        print(unit.code)
        if args.statement:
            print(f"--- statement ---\n{unit.statement[:600]}")
    return 0
