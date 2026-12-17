"""PrimeFaces datagrid pagination for problem lists.

Later pages come from an Ajax post to the datagrid with
``<id>_pagination=true``, ``<id>_skipChildren=true``, ``<id>_first``
and ``<id>_rows`` params (PrimeFaces 14 paginator.js, verified live
2026-12-13; single-page fetches in ``paging_fetch``).

Pattern adapted from eiga-cli's catalogue crawler: walk pages in
order, dedupe by ProgramID, stop on an empty/repeated page, and never
silently return a partial first page as if it were complete.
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
from .parsers_lists import parse_problems

__all__ = [
    "ProblemPage",
    "find_problem",
    "iter_problem_pages",
    "list_all_problems",
    "paginator_info",
]


@dataclass
class ProblemPage:
    first: int
    items: list[Problem]
    view_state: str


def iter_problem_pages(
    client: httpx.Client,
    level: int,
    category_index: int,
    track_index: int,
    set_index: int,
    on_page: Callable[[int, int], None] | None = None,
) -> Iterator[ProblemPage]:
    """Yield every page of a set's problem list, in order."""
    html = problem_list_html(client, level, category_index, track_index, set_index)
    items = parse_problems(html)
    if not items:
        return
    view_state = page_view_state(html, items)
    info = paginator_info(html)
    rows = info[0] if info else len(items)
    if rows <= 0:
        raise ProblemsError(f"invalid paginator page size: {rows}")
    total = info[1] if info else len(items)
    grid_id = datagrid_id(items)
    first = 0
    seen_ids: set[int | None] = set()
    while True:
        new_ids = [p.program_id for p in items if p.program_id not in seen_ids]
        if first > 0 and not new_ids:
            return  # repeated/empty page: stop (eiga-style guard)
        seen_ids.update(new_ids)
        if on_page:
            on_page(first // rows + 1 if rows else 1, total)
        yield ProblemPage(first=first, items=items, view_state=view_state)
        first += rows
        if first >= total:
            return
        items, view_state = fetch_problem_page(client, view_state, grid_id, first, rows)
        if not items:
            return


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


def find_problem(
    client: httpx.Client,
    level: int,
    category_index: int,
    track_index: int,
    set_index: int,
    problem_index: int | None = None,
    program_id: int | None = None,
) -> tuple[Problem, str]:
    """Locate a problem across all pages; return (problem, page ViewState).

    ``problem_index`` is the global 0-based position across pages.
    """
    if (problem_index is None) == (program_id is None):
        raise ProblemsError("give exactly one of problem_index / program_id")
    position = 0
    for page in iter_problem_pages(
        client, level, category_index, track_index, set_index
    ):
        for problem in page.items:
            if program_id is not None and problem.program_id == program_id:
                return problem, page.view_state
            if problem_index is not None and position == problem_index:
                return problem, page.view_state
            position += 1
    if program_id is not None:
        raise ProblemsError(f"ProgramID {program_id} not in this set's list")
    raise ProblemsError(f"problem index {problem_index} out of range")
