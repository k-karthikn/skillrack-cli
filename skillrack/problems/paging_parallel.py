"""Parallel datagrid page fetches from one ViewState + overlap check.

PrimeFaces paging posts are param-driven and honour ``<id>_first`` from a
reused ViewState (lab-verified 2026-12-21), unlike single-use command
posts. Pages after the first are fetched on cloned clients, then checked
for disjoint problem ids and expected row counts; any transport/parse
error or overlap returns None so the caller uses the sequential chain.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import httpx

from ..session import AuthError, clone_factory
from .models import Problem, ProblemsError
from .paging_fetch import fetch_problem_page

PAGING_WORKERS = 4
PAGE_ERRORS = (ProblemsError, AuthError, httpx.HTTPError)


@dataclass
class PageFetch:
    first: int
    items: list[Problem]
    view_state: str
    error: Exception | None = None


def _fetch_offset(factory, state, first: int) -> PageFetch:
    own = factory()
    try:
        items, view_state = fetch_problem_page(
            own, state.view_state, state.grid_id, first, state.rows
        )
        return PageFetch(first, items, view_state)
    except PAGE_ERRORS as exc:
        return PageFetch(first, [], "", error=exc)
    finally:
        own.close()


def _valid_pages(
    state, pages: list[PageFetch]
) -> list[PageFetch] | None:
    seen = {p.program_id for p in state.items if p.program_id is not None}
    for page in pages:
        if page.error is not None or not page.items:
            return None
        ids = [p.program_id for p in page.items]
        if len(ids) != len(set(ids)) or any(pid in seen for pid in ids):
            return None
        full_page = page.first + state.rows < state.total
        if full_page and len(page.items) != state.rows:
            return None
        seen.update(pid for pid in ids if pid is not None)
    return pages


def fetch_pages_parallel(
    client: httpx.Client, state, workers: int = PAGING_WORKERS
) -> list[PageFetch] | None:
    """Fetch all pages after page 0; None asks the caller to fall back."""
    offsets = list(range(state.rows, state.total, state.rows))
    if not offsets or workers <= 1:
        return None
    factory = clone_factory(client)
    with ThreadPoolExecutor(max_workers=min(workers, len(offsets))) as pool:
        pages = list(pool.map(lambda first: _fetch_offset(factory, state, first), offsets))
    return _valid_pages(state, pages)
