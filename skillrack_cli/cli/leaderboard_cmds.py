"""leaderboards command (code/MCQ board lists, read-only)."""

from __future__ import annotations

import argparse

import httpx

from .. import credentials, leaderboards, session
from .context import fail, require_client


def cmd_leaderboards(args: argparse.Namespace) -> int:
    client = require_client()
    if client is None:
        return fail("not logged in -- run 'login' first")
    try:
        result = leaderboards.fetch_board(
            client,
            args.type,
            page=None if args.all else (args.page or 0),
            rows_per_page=args.rows,
        )
    except httpx.HTTPError as exc:
        return fail(f"network error: {exc}")
    except (leaderboards.LeaderboardError, session.AuthError) as exc:
        return fail(str(exc))
    session.save_cookies(client)
    saved = credentials.saved_username() or ""
    own_roll = saved.split("@")[0] if saved else None
    print(leaderboards.format_board(result, own_roll=own_roll))
    return 0
