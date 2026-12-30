"""Shared JSF navigation: GET (retrying) + clicked-button POST helpers.

Feature packages pass their own error type; ``problems.nav`` keeps its
historical wrappers bound to ``ProblemsError``.
"""

from __future__ import annotations

import time

import httpx

from . import httputil
from .session import find_form_with_field


def check_response(
    response: httpx.Response, what: str, error: type[Exception] = httputil.ResponseError
) -> str:
    return httputil.check_response(response, what, error)


def get_html(
    client: httpx.Client,
    path: str,
    what: str,
    error: type[Exception] = httputil.ResponseError,
) -> str:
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
        if response.status_code in httputil.RETRYABLE_STATUSES and attempt < 2:
            last = error(f"{what}: HTTP {response.status_code}")
            time.sleep(0.5 * (2**attempt))
            continue
        return check_response(response, what, error)
    assert last is not None  # only a retryable failure can leave the loop
    raise last


def post_button(
    client: httpx.Client,
    html: str,
    button_id: str,
    fallback_path: str,
    what: str,
    error: type[Exception] = httputil.ResponseError,
) -> str:
    """POST a full form carrying only the clicked button (browser semantics).

    JSF queues an action event for *every* button param present (even
    empty), so sending the other buttons makes the last one win.
    """
    form = find_form_with_field(html, button_id)
    if form is None:
        raise error(f"{what}: button {button_id} not found on the page")
    data = {
        name: value
        for name, value in form.as_data().items()
        if name in {"jakarta.faces.ViewState", button_id} or name.endswith("_SUBMIT")
    }
    data[button_id] = button_id
    return check_response(
        client.post(form.action or fallback_path, data=data), what, error
    )


def pick(items, index: int, kind: str, error: type[Exception] = httputil.ResponseError):
    for item in items:
        if item.index == index:
            return item
    raise error(
        f"{kind} index {index} not found (available: {[item.index for item in items]})"
    )
