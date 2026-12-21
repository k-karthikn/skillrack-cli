"""leaderboards command (code/MCQ board lists, read-only)."""

from __future__ import annotations

import argparse

from .. import leaderboards
from .context import guarded, own_roll


def cmd_leaderboards(args: argparse.Namespace) -> int:
    result, code = guarded(
        lambda c: leaderboards.fetch_board(
            c,
            args.type,
            page=None if args.all else (args.page or 0),
            rows_per_page=args.rows,
            ranking=args.ranking,
        ),
        (leaderboards.LeaderboardError,),
    )
    if code:
        return code
    print(leaderboards.format_board(result, own_roll=own_roll()))
    return 0
