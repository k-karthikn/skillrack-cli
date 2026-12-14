"""problems units command: harvest a completed chapter's unit solutions."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import httpx

from .. import problems, session
from ..problems.learn_harvest import harvest_completed
from .context import fail, require_client


def cmd_problems_units(args: argparse.Namespace) -> int:
    client = require_client()
    if client is None:
        return fail("not logged in -- run 'login' first")
    try:
        chapter, units = harvest_completed(
            client, args.category, args.track, args.set_index
        )
    except httpx.HTTPError as exc:
        return fail(f"network error: {exc}")
    except (problems.ProblemsError, session.AuthError) as exc:
        return fail(str(exc))
    session.save_cookies(client)
    print(f"{chapter.title} [{chapter.status}] — {len(units)} units")
    for unit in units:
        print(f"\n### {unit.label}")
        print(unit.code)
        if args.statement:
            print(f"--- statement ---\n{unit.statement[:600]}")
    return 0
