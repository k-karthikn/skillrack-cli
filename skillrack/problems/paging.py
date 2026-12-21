"""PrimeFaces datagrid pagination for problem lists (page walking).

Later pages come from an Ajax post to the datagrid with
``<id>_pagination=true``, ``<id>_skipChildren=true``, ``<id>_first``
and ``<id>_rows`` params (PrimeFaces 14 paginator.js, verified live
2026-12-13; single-page fetches in ``paging_fetch``).

Pattern adapted from eiga-cli's catalogue crawler: walk pages in
order, dedupe by ProgramID, stop on an empty/repeated page, and never
silently return a partial first page as if it were complete. Pages
after page 0 are fetched in parallel from one ViewState and identity-
checked (``paging_parallel``), falling back to the sequential chain on
any error or overlap. Locating one problem / one page directly lives in
``paging_find``.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass

import httpx

from .models import Problem, ProblemsError
from .nav import problem_list_html
from .paging_fetch import (
    datagrid_id,
    fetch_problem_page,
    page_view_state,
    paginator_info,
)
from .paging_parallel import fetch_pages_parallel
from .parsers_lists import parse_problems

__all__ = [
    "ListState",
    "ProblemPage",
    "iter_problem_pages",
    "list_all_problems",
    "list_state",
    "pages_from_state",
    "paginator_info",
]


@dataclass
class ProblemPage:
    first: int
    items: list[Problem]
    view_state: str


@dataclass
class ListState:
    """First page of a set's list plus its paginator config."""

    items: list[Problem]
    view_state: str
    grid_id: str
    rows: int
    total: int


def list_state(
    client: httpx.Client,
    level: int,
    category_index: int,
    track_index: int,
    set_index: int,
) -> ListState | None:
    """Fetch the list page; None when the set has no problems."""
    html = problem_list_html(
        client, level, category_index, track_index, set_index
    )
    items = parse_problems(html)
    if not items:
        return None
    info = paginator_info(html)
    rows = info[0] if info else len(items)
    if rows <= 0:
        raise ProblemsError(f"invalid paginator page size: {rows}")
    return ListState(
        items=items,
        view_state=page_view_state(html, items),
        grid_id=datagrid_id(items),
        rows=rows,
        total=info[1] if info else len(items),
    )


def _pages_parallel(
    client: httpx.Client, state: ListState
) -> list[ProblemPage] | None:
    fetched = fetch_pages_parallel(client, state)
    if fetched is None:
        return None
    return [
        ProblemPage(first=page.first, items=page.items, view_state=page.view_state)
        for page in fetched
    ]


def pages_from_state(
    client: httpx.Client,
    state: ListState,
    on_page: Callable[[int, int], None] | None = None,
) -> Iterator[ProblemPage]:
    if on_page:
        on_page(1, state.total)
    yield ProblemPage(first=0, items=state.items, view_state=state.view_state)
    parallel = _pages_parallel(client, state)
    if parallel is not None:
        for number, page in enumerate(parallel, start=2):
            if on_page:
                on_page(number, state.total)
            yield page
        return
    items, view_state, first = state.items, state.view_state, 0
    seen_ids: set[int | None] = set()
    while True:
        new_ids = [p.program_id for p in items if p.program_id not in seen_ids]
        if first > 0 and not new_ids:
            return  # repeated/empty page: stop (eiga-style guard)
        seen_ids.update(new_ids)
        if first > 0:
            if on_page:
                on_page(first // state.rows + 1, state.total)
            yield ProblemPage(first=first, items=items, view_state=view_state)
        first += state.rows
        if first >= state.total:
            return
        items, view_state = fetch_problem_page(
            client, view_state, state.grid_id, first, state.rows
        )
        if not items:
            return


def iter_problem_pages(
    client: httpx.Client,
    level: int,
    category_index: int,
    track_index: int,
    set_index: int,
    on_page: Callable[[int, int], None] | None = None,
) -> Iterator[ProblemPage]:
    """Yield every page of a set's problem list, in order."""
    state = list_state(client, level, category_index, track_index, set_index)
    if state is None:
        return
    yield from pages_from_state(client, state, on_page)


def list_all_problems(
    client: httpx.Client,
    level: int,
    category_index: int,
    track_index: int,
    set_index: int,
    on_page: Callable[[int, int], None] | None = None,
) -> list[Problem]:
    """All problems in a set across every page (deduped, in order)."""
    result: list[Problem] = []
    seen: set[int | None] = set()
    for page in iter_problem_pages(
        client, level, category_index, track_index, set_index, on_page=on_page
    ):
        for problem in page.items:
            if problem.program_id not in seen:
                seen.add(problem.program_id)
                result.append(problem)
    return result
