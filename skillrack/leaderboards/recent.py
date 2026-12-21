"""Daily leaderboard second-tab activation (Past 7*24 Hours)."""

from __future__ import annotations

import httpx

from ..datatable import VIEWSTATE_FIELD, post_page
from .registry import FORM_MARKER, LeaderboardError, RecentTab


def recent_tab_payload(tab: RecentTab, view_state: str) -> dict[str, str]:
    container = tab.container
    return {
        "jakarta.faces.partial.ajax": "true",
        "jakarta.faces.source": container,
        "primefaces.ignoreautoupdate": "true",
        "jakarta.faces.partial.execute": container,
        "jakarta.faces.partial.render": container,
        container: container,
        f"{container}_contentLoad": "true",
        f"{container}_newTab": tab.new_tab,
        f"{container}_tabindex": "1",
        f"{container}_activeIndex": "1",
        FORM_MARKER: "1",
        VIEWSTATE_FIELD: view_state,
    }


def activate_recent(
    client: httpx.Client,
    url: str,
    tab: RecentTab,
    view_state: str,
) -> tuple[str, str]:
    """Switch to the lazy recent tab; return (table HTML, latest ViewState)."""
    data = recent_tab_payload(tab, view_state)
    fragment, new_view_state = post_page(
        client,
        url,
        data,
        table_id=tab.container,
        error=LeaderboardError,
        what="daily ranking tab",
    )
    if not fragment:
        raise LeaderboardError("daily ranking tab update missing")
    return fragment, new_view_state
