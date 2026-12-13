"""Public read-only API: list_* + get_problem_detail."""

from __future__ import annotations

import httpx

from .models import (
    CODE_PROGRAM_PATH,
    TRACKS_HOME_PATH,
    Category,
    Level,
    Problem,
    ProblemDetail,
    ProblemsError,
    ProgramSet,
    Track,
)
from .nav import category_html, check_response, get_html, set_page_html, track_page_html
from .paging import find_problem, iter_problem_pages, list_all_problems
from .parsers_detail import parse_problem_detail
from .parsers_lists import parse_categories, parse_levels, parse_sets, parse_tracks


def list_levels(client: httpx.Client) -> list[Level]:
    html = get_html(client, TRACKS_HOME_PATH, "programming levels")
    return parse_levels(html)


def list_categories(client: httpx.Client, level: int) -> list[Category]:
    return parse_categories(category_html(client, level))


def list_tracks(
    client: httpx.Client, level: int, category_index: int
) -> list[Track]:
    return parse_tracks(track_page_html(client, level, category_index))


def list_sets(
    client: httpx.Client, level: int, category_index: int, track_index: int
) -> list[ProgramSet]:
    return parse_sets(set_page_html(client, level, category_index, track_index))


def list_problems(
    client: httpx.Client,
    level: int,
    category_index: int,
    track_index: int,
    set_index: int,
    page: int | None = None,
) -> list[Problem]:
    """Problems in a set: all pages by default, or one 0-based page."""
    if page is None:
        return list_all_problems(
            client, level, category_index, track_index, set_index
        )
    for number, current in enumerate(
        iter_problem_pages(client, level, category_index, track_index, set_index)
    ):
        if number == page:
            return current.items
    raise ProblemsError(f"page {page} out of range")


def get_problem_detail(
    client: httpx.Client,
    level: int,
    category_index: int,
    track_index: int,
    set_index: int,
    problem_index: int | None = None,
    program_id: int | None = None,
) -> ProblemDetail:
    """Open a problem's detail page (statement + captcha). Read-only.

    Searches across all pages of the set (``problem_index`` is the
    global 0-based position).
    """
    problem, page_view_state = find_problem(
        client, level, category_index, track_index, set_index,
        problem_index=problem_index, program_id=program_id,
    )
    data = {
        "pcform_SUBMIT": "1",
        "jakarta.faces.ViewState": page_view_state,
        problem.button_id: problem.button_id,
    }
    detail_html = check_response(
        client.post(CODE_PROGRAM_PATH, data=data), f"problem {problem.program_id}"
    )
    return parse_problem_detail(detail_html)
