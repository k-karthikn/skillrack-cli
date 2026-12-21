"""Leaderboard registry: board key -> URL, datatable id, row shape."""

from __future__ import annotations

from dataclasses import dataclass

FORM_MARKER = "status_SUBMIT"
RANKINGS = ("all", "recent")


class LeaderboardError(RuntimeError):
    pass


@dataclass(frozen=True)
class RecentTab:
    """Second ranking tab (lazy-rendered until a tab-switch Ajax)."""

    container: str
    new_tab: str
    table_id: str


@dataclass(frozen=True)
class BoardSpec:
    url: str
    table_id: str
    daily: bool = False
    recent: RecentTab | None = None


DAILY_CHALLENGE_URL = (
    "/faces/candidate/leaderboarddailychallenge.xhtml?RT=DAILYCHALLENGE"
)
DAILY_TEST_URL = (
    "/faces/candidate/leaderboarddailychallenge.xhtml?RT=DAILYTEST"
)
RECENT_TAB = RecentTab(
    container="j_id_40",
    new_tab="j_id_40:j_id_4i",
    table_id="j_id_40:recentstatustbl",
)

BOARDS = {
    "code": BoardSpec(
        "/faces/candidate/leaderboardtest.xhtml?RT=codetest", "statustbl"
    ),
    "mcq": BoardSpec(
        "/faces/candidate/leaderboardmcq.xhtml?RT=CUMULATIVESCORE",
        "statustbl",
    ),
    "dailychallenge": BoardSpec(
        DAILY_CHALLENGE_URL, "j_id_40:statustbl", daily=True, recent=RECENT_TAB
    ),
    "dailytest": BoardSpec(
        DAILY_TEST_URL, "j_id_40:statustbl", daily=True, recent=RECENT_TAB
    ),
}


def board_config(board: str, ranking: str = "all") -> BoardSpec:
    try:
        spec = BOARDS[board]
    except KeyError:
        raise LeaderboardError(
            f"unknown board {board!r} (expected one of {sorted(BOARDS)})"
        ) from None
    if ranking not in RANKINGS:
        raise LeaderboardError(
            f"unknown ranking {ranking!r} (expected one of {list(RANKINGS)})"
        )
    if ranking == "recent" and spec.recent is None:
        raise LeaderboardError(
            f"ranking 'recent' is only supported for daily boards "
            f"(got {board!r})"
        )
    return spec
