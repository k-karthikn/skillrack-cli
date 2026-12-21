"""Read-only problem browsing over plain httpx (no browser, no JavaScript).

The drill-down levels -> categories -> tracks -> sets -> problem list ->
problem detail is ordinary JSF form POSTing: every step replays the
previous page's form with its latest ``jakarta.faces.ViewState`` plus the
clicked button id. Verified live against ``docs/02-problems.md``.

Stops at the detail page. Solver entry (captcha submit) and Save/Run
live in ``skillrack.solver`` and need explicit approval, because a
successful Run marks the problem solved.

Layout: ``models`` (dataclasses/routes), ``parsers_lists`` +
``parsers_detail`` (pure HTML parsers), ``nav`` (JSF transport + chain),
``api`` (public functions). Shared DOM/text helpers live in
``skillrack.htmlutil`` and ``skillrack.htmltext``.
"""

from .api import (
    get_problem_detail,
    list_categories,
    list_levels,
    list_problems,
    list_sets,
    list_tracks,
)
from .crawl import CrawlResult, crawl_catalogue
from .learn import Chapter, course_html, lesson_detail, open_chapter, parse_chapters
from .list_cache import clear_problem_list_cache, list_problems_cached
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
from .paging import iter_problem_pages, list_all_problems, paginator_info
from .paging_find import find_problem, list_page
from .parsers_detail import parse_problem_detail
from .parsers_lists import (
    parse_categories,
    parse_levels,
    parse_problems,
    parse_sets,
    parse_tracks,
)
from .solved import SolvedList, SolvedRow, fetch_solved, parse_solved

__all__ = [
    "CODE_PROGRAM_PATH",
    "GROUP_PATH",
    "TRACKS_HOME_PATH",
    "VALID_LEVELS",
    "Category",
    "Chapter",
    "CrawlResult",
    "Level",
    "Problem",
    "ProblemDetail",
    "ProblemsError",
    "ProgramSet",
    "SolvedList",
    "SolvedRow",
    "Track",
    "category_html",
    "check_response",
    "clear_problem_list_cache",
    "course_html",
    "crawl_catalogue",
    "fetch_solved",
    "find_problem",
    "get_html",
    "get_problem_detail",
    "iter_problem_pages",
    "lesson_detail",
    "level_url",
    "list_all_problems",
    "list_categories",
    "list_levels",
    "list_page",
    "list_problems",
    "list_problems_cached",
    "list_sets",
    "list_tracks",
    "open_chapter",
    "paginator_info",
    "parse_categories",
    "parse_chapters",
    "parse_levels",
    "parse_problem_detail",
    "parse_problems",
    "parse_sets",
    "parse_solved",
    "parse_tracks",
    "pick",
    "post_button",
    "problem_list_html",
    "set_page_html",
    "track_page_html",
]
