"""Library facade tests (mocked transport; no network/secrets)."""

from __future__ import annotations

import unittest
from urllib.parse import parse_qs

import httpx

from skillrack_cli import Skillrack
from skillrack_cli.solver.api import toggle_custom
from tests.fixtures_detail import DETAIL_HTML, LIST_HTML
from tests.fixtures_leaderboard import BOARD_PAGE_HTML
from tests.fixtures_pages import CATEGORIES_HTML, SETS_HTML, TRACKS_HTML
from tests.fixtures_solved import SOLVED_PAGE_HTML, SOLVED_TRACKS_HTML
from tests.fixtures_tutor import COURSE_HTML
from tests.support import make_client

VS_UPDATE = "j_id__v_0:jakarta.faces.ViewState:1"


def _partial(updates: dict[str, str]) -> str:
    body = "".join(
        f'<update id="{uid}"><![CDATA[{c}]]></update>' for uid, c in updates.items()
    )
    return f'<?xml version="1.0"?><partial-response><changes>{body}</changes></partial-response>'


def _handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if request.method == "GET" and path == "/faces/ui/profile.xhtml":
        return httpx.Response(
            200, text="<div>KARTHIKEYAN K-113224041083@vec</div><a>Logout</a>"
        )
    if request.method == "GET" and "leaderboardtest" in path:
        return httpx.Response(200, text=BOARD_PAGE_HTML)
    if request.method == "GET" and "viewsolved" in path:
        return httpx.Response(200, text=SOLVED_PAGE_HTML)
    if request.method == "GET":
        return httpx.Response(200, text=CATEGORIES_HTML)
    body = parse_qs(request.read().decode())
    keys = set(body)
    if "solcnt:j_id_3k_input" in keys:
        return httpx.Response(200, text=SOLVED_TRACKS_HTML)
    if "capval" in keys:
        from tests.fixtures_editor import MULTIFIB_EDITOR_HTML

        return httpx.Response(200, text=MULTIFIB_EDITOR_HTML)
    if "j_id_4i:cttbl:0:j_id_4q" in keys:
        return httpx.Response(200, text=DETAIL_HTML.replace("codeprogram", "tutorprogram"))
    if "pkglistform:cttbl:0:j_id_41" in keys:
        return httpx.Response(200, text=TRACKS_HTML)
    if "pkglistform:j_id_49:0:j_id_4h" in keys:
        return httpx.Response(200, text=SETS_HTML)
    if "cttbl:0:j_id_4u" in keys:
        return httpx.Response(200, text=LIST_HTML)
    if "pctbl:0:j_id_5w" in keys:
        return httpx.Response(200, text=DETAIL_HTML)
    if body.get("jakarta.faces.source", [""])[0] == "customtc":
        panel = '<textarea name="j_id_bt"></textarea><textarea name="j_id_bv"></textarea>'
        return httpx.Response(200, text=_partial({"customtcpanel": panel, VS_UPDATE: "VS2"}))
    if body.get("jakarta.faces.source", [""])[0] in ("j_id_bg", "j_id_bj"):
        return httpx.Response(200, text=_partial({"progresspanel": "Please wait...", VS_UPDATE: "VS3"}))
    if body.get("jakarta.faces.source", [""])[0] == "j_id_9c":
        return httpx.Response(200, text=_partial({"progresspanel": "Custom test case has passed.", VS_UPDATE: "VS4"}))
    if body.get("jakarta.faces.source", [""])[0] == "snappoll":
        return httpx.Response(200, text=_partial({VS_UPDATE: "VS1"}))
    return httpx.Response(500, text="unexpected")


class FacadeTests(unittest.TestCase):
    def test_ensure_caches_account(self) -> None:
        site = Skillrack(make_client(_handler))
        account = site.ensure()
        assert account is not None
        self.assertEqual(account.name, "KARTHIKEYAN K")
        self.assertIs(site.ensure(), account)

    def test_browse_solved_leaderboard(self) -> None:
        site = Skillrack(make_client(_handler))
        self.assertEqual(site.categories(2)[0].index, 0)
        solved = site.solved("tracks")
        self.assertEqual(solved.total, 121)
        board = site.leaderboard("code", page=0)
        self.assertEqual(board.entries[0].rank, 1)

    def test_solve_loop_custom(self) -> None:
        site = Skillrack(make_client(_handler))
        result = site.solve_problem(
            2, 0, 0, 0, program_id=9862, captcha_answer=48,
            blanks=["void", "int N", "N>0", "N-1", "N"],
            custom=("5", "1 2 3 4 5"),
        )
        self.assertTrue(result.success)


if __name__ == "__main__":
    unittest.main()
