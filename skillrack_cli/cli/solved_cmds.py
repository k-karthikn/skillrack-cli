"""problems solved command (View Solved counts, read-only)."""

from __future__ import annotations

import argparse

import httpx

from .. import problems, session
from ..problems.solved import SOLVED_TYPES, fetch_solved
from .context import fail, require_client


def cmd_problems_solved(args: argparse.Namespace) -> int:
    client = require_client()
    if client is None:
        return fail("not logged in -- run 'login' first")
    try:
        result = fetch_solved(client, args.type)
    except httpx.HTTPError as exc:
        return fail(f"network error: {exc}")
    except (problems.ProblemsError, session.AuthError, RuntimeError, ValueError) as exc:
        return fail(str(exc))
    session.save_cookies(client)
    total = f" ({result.total} Programs Solved)" if result.total is not None else ""
    print(f"{result.kind}{total}: {len(result.rows)} entries")
    for row in result.rows:
        print(f"  {row.count:>4}  {row.title}")
    return 0


__all__ = ["cmd_problems_solved", "SOLVED_TYPES"]
