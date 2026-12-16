"""JSF navigation: GET/POST helpers and the drill-down chain builders."""

from __future__ import annotations

import time

import httpx

from .. import httputil
from ..session import find_form_with_field
from .models import (
    CODE_PROGRAM_PATH,
    GROUP_PATH,
    VALID_LEVELS,
    ProblemsError,
)
from .parsers_lists import parse_categories, parse_sets, parse_tracks


def level_url(level: int) -> str:
    if level not in VALID_LEVELS:
        raise ProblemsError(
            f"invalid level {level!r} (expected one of {VALID_LEVELS})"
        )
    if level == 1:
        return "/faces/candidate/lev1.xhtml"
    return f"{GROUP_PATH}?gt=CODETRACK&lev={level}"


def check_response(response: httpx.Response, what: str) -> str:
    return httputil.check_response(response, what, ProblemsError)


def get_html(client: httpx.Client, path: str, what: str) -> str:
    """GET with small retry/backoff on transient network failures only.

    The site drops connections intermittently (observed DNS/SSL timeouts);
    GETs are idempotent so retrying them is safe. POSTs are never retried.
    """
    last: Exception | None = None
    for attempt in range(3):
        try:
            response = client.get(path)
        except httpx.TransportError as exc:
            last = exc
            if attempt < 2:
                time.sleep(0.5 * (2**attempt))
            continue
        if (response.status_code in httputil.RETRYABLE_STATUSES
                and attempt < 2):
            last = httputil.ResponseError(
                f"{what}: HTTP {response.status_code}"
            )
            time.sleep(0.5 * (2**attempt))
            continue
        return check_response(response, what)
    assert last is not None  # only a retryable failure can leave the loop
    raise last


def post_button(
    client: httpx.Client, html: str, button_id: str, fallback_path: str, what: str
) -> str:
    form = find_form_with_field(html, button_id)
    if form is None:
        raise ProblemsError(f"{what}: button {button_id} not found on the page")
    # A browser submits only the clicked button. JSF queues an action event
    # for *every* button param present (even empty), so sending the other
    # buttons would make the last one win -- verified live: every Solve
    # button opened the last problem until this filter was added.
    data = {
        name: value
        for name, value in form.as_data().items()
        if name in {"jakarta.faces.ViewState", button_id} or name.endswith("_SUBMIT")
    }
    data[button_id] = button_id
    return check_response(
        client.post(form.action or fallback_path, data=data), what
    )


def pick(items, index: int, kind: str):
    for item in items:
        if item.index == index:
            return item
    raise ProblemsError(
        f"{kind} index {index} not found (available: "
        f"{[item.index for item in items]})"
    )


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
