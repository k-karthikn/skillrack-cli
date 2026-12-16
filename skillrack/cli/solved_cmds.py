"""problems solved command (View Solved counts, read-only)."""

from __future__ import annotations

import argparse

from ..problems.solved import SOLVED_TYPES, fetch_solved
from .context import guarded


def cmd_problems_solved(args: argparse.Namespace) -> int:
    result, code = guarded(
        lambda c: fetch_solved(c, args.type), (RuntimeError, ValueError)
    )
    if code:
        return code
    total = f" ({result.total} Programs Solved)" if result.total is not None else ""
    print(f"{result.kind}{total}: {len(result.rows)} entries")
    for row in result.rows:
        print(f"  {row.count:>4}  {row.title}")
    return 0


__all__ = ["SOLVED_TYPES", "cmd_problems_solved"]
