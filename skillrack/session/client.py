"""httpx client factory, site constants, and cookie persistence."""

from __future__ import annotations

import logging
from collections.abc import Callable

import httpx

from ..config import cookies_path, forget_file, read_json, write_json_private

BASE_URL = "https://www.skillrack.com"
# The site answers on both the apex and the www host, and a container session
# created on one is not necessarily visible on the other (JSESSIONID is
# host-scoped). Try www first, then apex.
BASE_URLS = ("https://www.skillrack.com", "https://skillrack.com")

LOGIN_PATH = "/j_security_check"
LOGIN_PAGE_PATH = "/faces/ui/login.xhtml"
HOME_PATH = "/faces/ui/profile.xhtml"
PROFILE_PATH = "/faces/candidate/manageprofile.xhtml"
GATE_PASSWORD_PLACEHOLDER = "Your Current Password"

logger = logging.getLogger(__name__)

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36"
)


def new_client(
    base_url: str | None = None,
    *,
    transport: httpx.BaseTransport | None = None,
) -> httpx.Client:
    return httpx.Client(
        base_url=base_url or BASE_URL,
        timeout=httpx.Timeout(45.0, connect=15.0),
        headers={"User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9"},
        follow_redirects=True,
        transport=transport,
    )


def clone_factory(template: httpx.Client) -> Callable[[], httpx.Client]:
    """Snapshot URL/cookies/transport, then build independent clients.

    Parallel JSF branches need their own session view (a command post's
    ViewState is single-use), so each worker drills on its own client
    with a copy of the cookie jar. The transport is shared so mocked
    tests stay hermetic and production keeps its connection settings.
    """
    base_url = str(template.base_url)
    current = template._transport
    # A real HTTPTransport owns sockets and must not be shared between
    # threads: closing one clone would close every other clone's pool.
    # Test transports (MockTransport) are stateless, so share those.
    transport = None if isinstance(current, httpx.HTTPTransport) else current
    cookies = [
        (c.name, c.value, c.domain, c.path) for c in template.cookies.jar
    ]

    def make() -> httpx.Client:
        client = new_client(base_url, transport=transport)
        for name, value, domain, path in cookies:
            client.cookies.set(name, value, domain=domain, path=path)
        return client

    return make


# --------------------------------------------------------------------------- #
# cookie persistence
# --------------------------------------------------------------------------- #


def save_cookies(client: httpx.Client, base_url: str | None = None) -> None:
    jar = []
    for cookie in client.cookies.jar:
        jar.append(
            {
                "name": cookie.name,
                "value": cookie.value,
                "domain": cookie.domain,
                "path": cookie.path,
                "secure": cookie.secure,
                "expires": cookie.expires,
            }
        )
    host = base_url or str(client.base_url)
    write_json_private(cookies_path(), {"base_url": host, "cookies": jar})


def saved_base_url() -> str:
    """The host the cached session belongs to (cookies are host-scoped)."""
    value = read_json(cookies_path()).get("base_url")
    if isinstance(value, str) and value in BASE_URLS:
        return value
    return BASE_URL


def load_cookies(client: httpx.Client) -> int:
    data = read_json(cookies_path())
    cookies = data.get("cookies")
    if not isinstance(cookies, list):
        return 0
    loaded = 0
    for cookie in cookies:
        try:
            client.cookies.set(
                cookie["name"],
                cookie["value"],
                domain=cookie.get("domain") or "",
                path=cookie.get("path") or "/",
            )
            loaded += 1
        except (KeyError, TypeError, ValueError) as exc:
            logger.warning("skipping malformed saved cookie: %s", exc)
            continue
    return loaded


def clear_cookies() -> bool:
    return forget_file(cookies_path())


def has_saved_cookies() -> bool:
    cookies = read_json(cookies_path()).get("cookies")
    return bool(cookies)
