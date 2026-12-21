"""Parallel set fetches for the catalogue crawler (lab-verified 2026-12-21).

A JSF command post's ViewState is single-use, so every branch must drill
from scratch; workers therefore share only the cookie jar (cloned
client), never a page. ``pool.map`` keeps results in submission order and
failures are values, so the walker applies them exactly like the
sequential path. ``workers=1`` keeps that sequential path unchanged.
"""

from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

import httpx

from ..session import AuthError, clone_factory
from .api import list_all_problems
from .models import Category, Problem, ProblemsError, ProgramSet, Track

CRAWL_ERRORS = (ProblemsError, AuthError, httpx.HTTPError)


@dataclass
class SetFetch:
    program_set: ProgramSet
    problems: list[Problem] = field(default_factory=list)
    error: Exception | None = None


def _fetch_one(
    client: httpx.Client,
    level: int,
    category: Category,
    track: Track,
    program_set: ProgramSet,
) -> SetFetch:
    try:
        items = list_all_problems(
            client, level, category.index, track.index, program_set.index
        )
        return SetFetch(program_set, items)
    except CRAWL_ERRORS as exc:
        return SetFetch(program_set, error=exc)


def _fetch_own(
    factory: Callable[[], httpx.Client],
    level: int,
    category: Category,
    track: Track,
    program_set: ProgramSet,
) -> SetFetch:
    own = factory()
    try:
        return _fetch_one(own, level, category, track, program_set)
    finally:
        own.close()


def fetch_sets(
    client: httpx.Client,
    level: int,
    category: Category,
    track: Track,
    sets: list[ProgramSet],
    workers: int,
) -> list[SetFetch]:
    """Fetch every set's problem list; order matches ``sets``."""
    if workers <= 1 or len(sets) <= 1:
        return [
            _fetch_one(client, level, category, track, program_set)
            for program_set in sets
        ]
    factory = clone_factory(client)
    with ThreadPoolExecutor(max_workers=min(workers, len(sets))) as pool:
        return list(
            pool.map(
                lambda program_set: _fetch_own(
                    factory, level, category, track, program_set
                ),
                sets,
            )
        )


__all__ = ["CRAWL_ERRORS", "SetFetch", "fetch_sets"]
