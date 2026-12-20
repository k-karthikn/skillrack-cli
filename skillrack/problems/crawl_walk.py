"""In-order catalogue walkers (levels -> categories -> tracks -> sets)."""

from __future__ import annotations

from typing import TYPE_CHECKING

import httpx

from ..session import AuthError
from .api import list_all_problems
from .models import Category, Problem, ProblemsError, ProgramSet, Track
from .nav import category_html, set_page_html, track_page_html
from .parsers_lists import parse_categories, parse_sets, parse_tracks

if TYPE_CHECKING:
    from .crawl import _CrawlState

CRAWL_ERRORS = (ProblemsError, AuthError, httpx.HTTPError)


def _problem_row(problem: Problem) -> dict:
    return {
        "program_id": problem.program_id,
        "title": problem.title,
        "solved_by": problem.solved_by,
    }


def crawl_set(
    state: _CrawlState,
    client: httpx.Client,
    level: int,
    category: Category,
    track: Track,
    program_set: ProgramSet,
    track_row: dict,
) -> None:
    state.progress(f"set {program_set.title}")
    try:
        items = list_all_problems(
            client, level, category.index, track.index, program_set.index
        )
    except CRAWL_ERRORS as exc:
        state.failures.append(f"set {program_set.title}: {exc}")
        return
    rows = []
    for problem in items:
        if problem.program_id in state.seen_problems:
            state.duplicates += 1
            continue
        state.seen_problems.add(problem.program_id)
        rows.append(_problem_row(problem))
    state.problems_done += len(rows)
    state.sets_done += 1
    track_row["sets"].append(
        {
            "title": program_set.title,
            "language": program_set.language,
            "challenges_count": program_set.challenges_count,
            "problems": rows,
        }
    )


def crawl_track(
    state: _CrawlState,
    client: httpx.Client,
    level: int,
    category: Category,
    track: Track,
    cat_row: dict,
) -> None:
    state.progress(f"track {track.title}")
    try:
        sets = parse_sets(
            set_page_html(client, level, category.index, track.index)
        )
    except CRAWL_ERRORS as exc:
        state.failures.append(f"track {track.title}: {exc}")
        return
    track_row: dict = {
        "index": track.index, "title": track.title, "sets": [],
    }
    cat_row["tracks"].append(track_row)
    for program_set in sets:
        if state.check_cap():
            break
        crawl_set(
            state, client, level, category, track, program_set, track_row
        )


def crawl_category(
    state: _CrawlState,
    client: httpx.Client,
    level: int,
    category: Category,
    level_row: dict,
) -> None:
    state.progress(f"level {level} category {category.title}")
    try:
        tracks = parse_tracks(track_page_html(client, level, category.index))
    except CRAWL_ERRORS as exc:
        state.failures.append(f"level {level}/{category.title}: {exc}")
        return
    cat_row: dict = {
        "index": category.index,
        "title": category.title,
        "label": category.label,
        "tracks": [],
    }
    level_row["categories"].append(cat_row)
    for track in tracks:
        if state.check_cap():
            break
        crawl_track(state, client, level, category, track, cat_row)


def crawl_level(
    state: _CrawlState,
    client: httpx.Client,
    level: int,
    catalogue: dict,
) -> None:
    state.progress(f"level {level}")
    try:
        categories = parse_categories(category_html(client, level))
    except CRAWL_ERRORS as exc:
        state.failures.append(f"level {level}: {exc}")
        return
    level_row: dict = {"level": level, "categories": []}
    catalogue["levels"].append(level_row)
    for category in categories:
        if state.check_cap():
            break
        crawl_category(state, client, level, category, level_row)
