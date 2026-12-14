"""Read-only problem browsing over plain httpx (no browser, no JavaScript).

The drill-down levels -> categories -> tracks -> sets -> problem list ->
problem detail is ordinary JSF form POSTing: every step replays the
previous page's form with its latest ``jakarta.faces.ViewState`` plus the
clicked button id. Verified live against ``docs/02-problems.md``.

Stops at the detail page. Solver entry (captcha submit) and Save/Run
live in ``skillrack_cli.solver`` and need explicit approval, because a
successful Run marks the problem solved.

Layout: ``models`` (dataclasses/routes), ``parsers_lists`` +
``parsers_detail`` (pure HTML parsers), ``nav`` (JSF transport + chain),
``api`` (public functions). Shared DOM helpers live in
``skillrack_cli.htmlutil``.
"""

from .api import (
    get_problem_detail,
    list_categories,
    list_levels,
    list_problems,
    list_sets,
    list_tracks,
)
from .models import (
    CODE_PROGRAM_PATH,
    GROUP_PATH,
    TRACKS_HOME_PATH,
    VALID_LEVELS,
    Category,
    Level,
    Problem,
    ProblemDetail,
    ProblemsError,
    ProgramSet,
    Track,
)
from .nav import (
    category_html,
    check_response,
    get_html,
    level_url,
    pick,
    post_button,
    problem_list_html,
    set_page_html,
    track_page_html,
)
from .crawl import CrawlResult, crawl_catalogue
from .solved import SolvedList, SolvedRow, fetch_solved, parse_solved
from .learn import Chapter, course_html, lesson_detail, open_chapter, parse_chapters
from .paging import find_problem, iter_problem_pages, list_all_problems, paginator_info
from .parsers_detail import parse_problem_detail
from .parsers_lists import (
    parse_categories,
    parse_levels,
    parse_problems,
    parse_sets,
    parse_tracks,
)

# Back-compat private aliases used by probes/tests.
_category_html = category_html
_get_html = get_html
_post_button = post_button
_problem_list_html = problem_list_html
_set_page_html = set_page_html
_track_page_html = track_page_html

__all__ = [
    "CODE_PROGRAM_PATH",
    "GROUP_PATH",
    "TRACKS_HOME_PATH",
    "VALID_LEVELS",
    "Category",
    "Chapter",
    "SolvedList",
    "SolvedRow",
    "CrawlResult",
    "Level",
    "Problem",
    "ProblemDetail",
    "ProblemsError",
    "ProgramSet",
    "Track",
    "category_html",
    "check_response",
    "crawl_catalogue",
    "fetch_solved",
    "find_problem",
    "iter_problem_pages",
    "get_html",
    "get_problem_detail",
    "level_url",
    "list_categories",
    "list_levels",
    "list_problems",
    "list_sets",
    "list_all_problems",
    "list_tracks",
    "paginator_info",
    "parse_categories",
    "parse_levels",
    "parse_problem_detail",
    "parse_problems",
    "parse_solved",
    "parse_sets",
    "parse_tracks",
    "pick",
    "post_button",
    "problem_list_html",
    "set_page_html",
    "track_page_html",
]
