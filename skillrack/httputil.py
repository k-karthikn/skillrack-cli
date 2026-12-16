"""Shared HTTP response checks: view/session expiry and HTTP status errors."""

from __future__ import annotations

import httpx

from .session import AuthError

VIEW_EXPIRE_PATH = "/viewexpire.xhtml"
RETRYABLE_STATUSES = frozenset({429, 502, 503, 504})


class ResponseError(RuntimeError):
    """Default error type for unexpected HTTP responses."""


def check_response(
    response: httpx.Response, what: str, error_type: type[Exception] = ResponseError
) -> str:
    if VIEW_EXPIRE_PATH in str(response.url):
        raise error_type(
            f"{what}: the site expired the view (stale ViewState) -- retry"
        )
    if response.status_code != 200:
        raise error_type(f"{what}: HTTP {response.status_code}")
    text = response.text
    if 'name="j_password"' in text and "Logout" not in text:
        raise AuthError("session expired -- run 'skillrack-cli login'")
    return text
