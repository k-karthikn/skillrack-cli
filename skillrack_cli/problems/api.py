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
    if level == 1:
        # Tutorials: a "track" is a course; its rows are chapters.
        # Mapped onto ProgramSet for CLI compatibility (count = units).
        from .learn import course_html, parse_chapters

        return [
            ProgramSet(
                index=chapter.index,
                title=chapter.title,
                language=chapter.language,
                challenges_count=chapter.units,
                button_id=chapter.button_id,
                status=chapter.status,
            )
            for chapter in parse_chapters(
                course_html(client, category_index, track_index)
            )
        ]
    return parse_sets(set_page_html(client, level, category_index, track_index))


def list_problems(
    client: httpx.Client,
    level: int,
    category_index: int,
    track_index: int,
    set_index: int,
    page: int | None = None,
) -> list[Problem]:
    """Problems in a set: all pages by default, or one 0-based page.

    Level 1: ``set_index`` is a chapter index; returns the opened
    lesson as a single-row list.
    """
    if level == 1:
        if page not in (None, 0):
            raise ProblemsError(f"page {page} out of range for a lesson")
        from .learn import lesson_detail, open_chapter

        _chapter, lesson_html = open_chapter(
            client, category_index, track_index, set_index
        )
        detail = lesson_detail(lesson_html, _chapter)
        return [
            Problem(
                index=0,
                title=detail.title or _chapter.title,
                program_id=detail.program_id,
                solved_by=None,
                button_id="",
            )
        ]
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
    global 0-based position). Level 1: ``set_index`` is a chapter
    index and the lesson gate/summary is returned as the detail.
    """
    if level == 1:
        if (problem_index is None) == (program_id is None):
            raise ProblemsError("give exactly one of problem_index / program_id")
        if problem_index not in (None, 0):
            raise ProblemsError("Level 1 lessons are single-unit; use --problem 0")
        from .learn import lesson_detail, open_chapter

        chapter, lesson_html = open_chapter(
            client, category_index, track_index, set_index
        )
        detail = lesson_detail(lesson_html, chapter)
        if program_id is not None and detail.program_id not in (None, program_id):
            raise ProblemsError(
                f"ProgramID {program_id} is not this lesson ({detail.program_id})"
            )
        return detail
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
