"""Locate one problem or one page without walking earlier pages.

The paginator honours ``_first`` from the list page's ViewState
(lab-verified 2026-12-21), so a known 0-based index or page costs one
Ajax post instead of up to N. ProgramID lookups still scan: ids are
not ordered across pages.
"""

from __future__ import annotations

import httpx

from .models import Problem, ProblemsError
from .paging import ListState, list_state, pages_from_state
from .paging_fetch import fetch_problem_page

__all__ = ["find_problem", "list_page"]


def list_page(
    client: httpx.Client,
    level: int,
    category_index: int,
    track_index: int,
    set_index: int,
    page: int,
) -> list[Problem]:
    """One 0-based page; jumps straight to it instead of walking pages."""
    if page < 0:
        raise ProblemsError(f"page {page} out of range")
    state = list_state(client, level, category_index, track_index, set_index)
    if state is None:
        return []
    first = page * state.rows
    if first == 0:
        return state.items
    if first >= state.total:
        raise ProblemsError(f"page {page} out of range")
    items, _ = fetch_problem_page(
        client, state.view_state, state.grid_id, first, state.rows
    )
    return items


def _problem_at_index(
    client: httpx.Client, state: ListState, index: int
) -> tuple[Problem, str]:
    """Problem at a global 0-based position, jumping to its page."""
    if not 0 <= index < state.total:
        raise ProblemsError(f"problem index {index} out of range")
    first = (index // state.rows) * state.rows
    if first == 0:
        return state.items[index], state.view_state
    items, view_state = fetch_problem_page(
        client, state.view_state, state.grid_id, first, state.rows
    )
    offset = index - first
    if offset >= len(items):
        raise ProblemsError(f"problem index {index} missing from page {first}")
    return items[offset], view_state


def find_problem(
    client: httpx.Client,
    level: int,
    category_index: int,
    track_index: int,
    set_index: int,
    problem_index: int | None = None,
    program_id: int | None = None,
) -> tuple[Problem, str]:
    """Locate a problem; return (problem, page ViewState).

    ``problem_index`` is the global 0-based position across pages (one
    direct page post). ``program_id`` scans pages -- ids are not ordered.
    """
    if (problem_index is None) == (program_id is None):
        raise ProblemsError("give exactly one of problem_index / program_id")
    state = list_state(client, level, category_index, track_index, set_index)
    if state is None:
        raise ProblemsError("this set's problem list is empty")
    if problem_index is not None:
        return _problem_at_index(client, state, problem_index)
    for page in pages_from_state(client, state):
        for problem in page.items:
            if problem.program_id == program_id:
                return problem, page.view_state
    raise ProblemsError(f"ProgramID {program_id} not in this set's list")
