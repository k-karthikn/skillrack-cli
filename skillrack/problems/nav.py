"""Problems drill-down chain builders over the shared ``skillrack.nav``."""

from __future__ import annotations

import httpx

from .. import nav as _nav
from .models import (
    CODE_PROGRAM_PATH,
    GROUP_PATH,
    VALID_LEVELS,
    ProblemsError,
)
from .parsers_lists import parse_categories, parse_sets, parse_tracks


def level_url(level: int) -> str:
    if level not in VALID_LEVELS:
        raise ProblemsError(f"invalid level {level!r} (expected one of {VALID_LEVELS})")
    if level == 1:
        return "/faces/candidate/lev1.xhtml"
    return f"{GROUP_PATH}?gt=CODETRACK&lev={level}"


def check_response(response: httpx.Response, what: str) -> str:
    return _nav.check_response(response, what, ProblemsError)


def get_html(client: httpx.Client, path: str, what: str) -> str:
    return _nav.get_html(client, path, what, ProblemsError)


def post_button(
    client: httpx.Client, html: str, button_id: str, fallback_path: str, what: str
) -> str:
    return _nav.post_button(client, html, button_id, fallback_path, what, ProblemsError)


def pick(items, index: int, kind: str):
    return _nav.pick(items, index, kind, ProblemsError)


def category_html(client: httpx.Client, level: int) -> str:
    if level == 1:
        # Level 1 is the Learn hub (lev1.xhtml); its tutorial catalogue
        # lives at gt=CODETUTOR with the same pkglistform expand buttons
        # as CODETRACK levels. Verified live 2026-12-13.
        return get_html(client, f"{GROUP_PATH}?gt=CODETUTOR", "level 1 (tutorials)")
    return get_html(client, level_url(level), f"level {level}")


def track_page_html(client: httpx.Client, level: int, category_index: int) -> str:
    html = category_html(client, level)
    category = pick(parse_categories(html), category_index, "category")
    return post_button(
        client, html, category.button_id, GROUP_PATH, f"category {category_index}"
    )


def set_page_html(
    client: httpx.Client, level: int, category_index: int, track_index: int
) -> str:
    html = track_page_html(client, level, category_index)
    track = pick(parse_tracks(html), track_index, "track")
    return post_button(
        client, html, track.button_id, GROUP_PATH, f"track {track_index}"
    )


def problem_list_html(
    client: httpx.Client,
    level: int,
    category_index: int,
    track_index: int,
    set_index: int,
) -> str:
    html = set_page_html(client, level, category_index, track_index)
    program_set = pick(parse_sets(html), set_index, "set")
    return post_button(
        client, html, program_set.button_id, CODE_PROGRAM_PATH, f"set {set_index}"
    )
