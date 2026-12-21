"""In-order catalogue walkers (levels -> categories -> tracks -> sets).

Sets inside one track are fetched in small parallel batches when
``workers > 1`` (``crawl_sets``); everything else stays in document
order so the JSON shape and cap semantics are unchanged.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import httpx

from .crawl_sets import CRAWL_ERRORS, fetch_sets
from .models import Category, ProgramSet, Track
from .nav import category_html, set_page_html, track_page_html
from .parsers_lists import parse_categories, parse_sets, parse_tracks

if TYPE_CHECKING:
    from .crawl import _CrawlState

__all__ = ["CRAWL_ERRORS", "crawl_level"]


def _crawl_sets(
    state: _CrawlState,
    client: httpx.Client,
    level: int,
    category: Category,
    track: Track,
    sets: list[ProgramSet],
    track_row: dict,
) -> None:
    pending = list(sets)
    while pending and not state.check_cap():
        limit = state.remaining_sets()
        size = min(len(pending), limit if limit is not None else state.workers)
        batch, pending = pending[:size], pending[size:]
        for program_set in batch:
            state.progress(f"set {program_set.title}")
        for fetched in fetch_sets(
            client, level, category, track, batch, state.workers
        ):
            state.apply_set(
                track_row, fetched.program_set,
                fetched.problems, fetched.error,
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
    _crawl_sets(state, client, level, category, track, sets, track_row)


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
