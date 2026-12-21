"""problems levels/categories/tracks/sets/list commands (read-only)."""

from __future__ import annotations

import argparse

from .. import problems
from .context import guarded


def cmd_problems_levels(_: argparse.Namespace) -> int:
    levels, code = guarded(problems.list_levels)
    if code:
        return code
    for level in levels:
        print(f"{level.label:8} lev={level.lev}  {level.href}")
    return 0


def cmd_problems_categories(args: argparse.Namespace) -> int:
    categories, code = guarded(lambda c: problems.list_categories(c, args.level))
    if code:
        return code
    for category in categories:
        tag = f" [{category.label}]" if category.label else ""
        print(f"{category.index}  {category.title}{tag}")
        if category.description:
            print(f"    {category.description}")
    return 0


def cmd_problems_tracks(args: argparse.Namespace) -> int:
    tracks, code = guarded(
        lambda c: problems.list_tracks(c, args.level, args.category)
    )
    if code:
        return code
    for track in tracks:
        print(f"{track.index}  {track.title}")
        if track.description:
            print(f"    {track.description}")
    return 0


def cmd_problems_sets(args: argparse.Namespace) -> int:
    sets, code = guarded(
        lambda c: problems.list_sets(c, args.level, args.category, args.track)
    )
    if code:
        return code
    for program_set in sets:
        meta = []
        if program_set.language:
            meta.append(program_set.language)
        if program_set.challenges_count is not None:
            meta.append(f"{program_set.challenges_count} challenges")
        suffix = f"  ({', '.join(meta)})" if meta else ""
        tag = f"[{program_set.status.upper()}] " if program_set.status else ""
        print(f"{program_set.index}  {tag}{program_set.title}{suffix}")
    return 0


def cmd_problems_list(args: argparse.Namespace) -> int:
    items, code = guarded(
        lambda c: problems.list_problems_cached(
            c, args.level, args.category, args.track, args.set_index,
            page=args.page,
        )
    )
    if code:
        return code
    for position, problem in enumerate(items):
        solved = (
            f"  solved by {problem.solved_by}"
            if problem.solved_by is not None
            else ""
        )
        print(f"{position}  [{problem.program_id}] {problem.title}{solved}")
    return 0
