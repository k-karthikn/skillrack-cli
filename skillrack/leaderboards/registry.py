"""Leaderboard registry: board key -> URL + datatable id + row shape."""

from __future__ import annotations

BOARDS = {
    "code": ("/faces/candidate/leaderboardtest.xhtml?RT=codetest", "statustbl"),
    "mcq": (
        "/faces/candidate/leaderboardmcq.xhtml?RT=CUMULATIVESCORE",
        "statustbl",
    ),
    "dailychallenge": (
        "/faces/candidate/leaderboarddailychallenge.xhtml?RT=DAILYCHALLENGE",
        "j_id_40:statustbl",
    ),
    "dailytest": (
        "/faces/candidate/leaderboarddailychallenge.xhtml?RT=DAILYTEST",
        "j_id_40:statustbl",
    ),
}

# Daily boards parse the ranking rows as [pic, name, count, college, branch].
DAILY_BOARDS = frozenset({"dailychallenge", "dailytest"})

FORM_MARKER = "status_SUBMIT"


class LeaderboardError(RuntimeError):
    pass


def board_config(board: str) -> tuple[str, str, bool]:
    """(url, datatable id, daily row shape) for a board key."""
    try:
        url, table_id = BOARDS[board]
    except KeyError:
        raise LeaderboardError(
            f"unknown board {board!r} (expected one of {sorted(BOARDS)})"
        ) from None
    return url, table_id, board in DAILY_BOARDS
