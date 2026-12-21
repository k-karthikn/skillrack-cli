"""Leaderboard tests: parsing, paging posts, own-entry marker, CLI parse."""

from __future__ import annotations

import unittest
import unittest.mock
from urllib.parse import parse_qs

import httpx

from skillrack import cli, leaderboards
from skillrack.leaderboards import board as leaderboard_board
from tests.fixtures_leaderboard import (
    BOARD_PAGE2_FRAGMENT,
    BOARD_PAGE_HTML,
    DAILY_BOARD_PAGE2_FRAGMENT,
    DAILY_BOARD_PAGE_HTML,
    DAILY_RECENT_PAGE2_FRAGMENT,
    DAILY_RECENT_PAGE_HTML,
)
from tests.support import make_client, partial_fragment


def _partial(fragment: str) -> str:
    return partial_fragment("statustbl", fragment)


class LeaderboardTests(unittest.TestCase):
    def _fetch_small(self, client, board, rows=2, **kwargs):
        """fetch_board with the live 100-row page size patched down."""
        with unittest.mock.patch.object(leaderboard_board, "BOARD_ROWS", rows):
            return leaderboards.fetch_board(
                client, board, rows_per_page=rows, **kwargs
            )

    def test_parse_first_page_ranks(self) -> None:
        entries = leaderboards.parse_rows(BOARD_PAGE_HTML)
        self.assertEqual([e.rank for e in entries], [1, 2])
        self.assertEqual(entries[0].name, "USER ONE")
        self.assertEqual(entries[1].score, 38)

    def test_all_pages_posting_and_rank_offset(self) -> None:
        seen: list[dict] = []

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=BOARD_PAGE_HTML)
            body = parse_qs(request.read().decode())
            seen.append(body)
            first = body["statustbl_first"][0]
            if first == "2":
                return httpx.Response(200, text=_partial(BOARD_PAGE2_FRAGMENT))
            return httpx.Response(200, text=_partial(""))

        result = self._fetch_small(make_client(handler), "code")
        self.assertEqual([e.rank for e in result.entries], [1, 2, 3])
        self.assertEqual(seen[0]["statustbl_pagination"], ["true"])
        self.assertEqual(seen[0]["statustbl_first"], ["2"])
        self.assertIn("Last updated on:", result.note or "")

    def test_repeated_page_stops_pagination(self) -> None:
        posts: list[str] = []
        fragment = (
            '<tr data-ri="2"><td>USER THREE</td><td>CSE</td><td>333</td>'
            "<td>5</td></tr>"
            '<tr data-ri="3"><td>USER FOUR</td><td>CSE</td><td>444</td>'
            "<td>4</td></tr>"
        )

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=BOARD_PAGE_HTML)
            body = parse_qs(request.read().decode())
            posts.append(body["statustbl_first"][0])
            return httpx.Response(200, text=_partial(fragment))

        result = self._fetch_small(make_client(handler), "code")
        self.assertEqual([e.name for e in result.entries], [
            "USER ONE", "USER TWO", "USER THREE", "USER FOUR",
        ])
        self.assertEqual(result.pages_fetched, 2)
        self.assertEqual(posts, ["2", "4"])

    def test_board_page_cap_stops_pagination(self) -> None:
        posts: list[str] = []

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=BOARD_PAGE_HTML)
            body = parse_qs(request.read().decode())
            first = body["statustbl_first"][0]
            posts.append(first)
            fragment = (
                f'<tr data-ri="{first}"><td>USER {first}</td><td>IT</td>'
                f"<td>{first}</td><td>1</td></tr>"
            )
            return httpx.Response(200, text=_partial(fragment))

        with unittest.mock.patch.object(leaderboard_board, "MAX_BOARD_PAGES", 2):
            result = self._fetch_small(make_client(handler), "code")
        self.assertEqual(result.pages_fetched, 2)
        self.assertEqual(posts, ["2"])
        self.assertEqual(
            [e.name for e in result.entries], ["USER ONE", "USER TWO", "USER 2"]
        )

    def test_missing_viewstate_raises_leaderboard_error(self) -> None:
        html = BOARD_PAGE_HTML.replace('value="VS-BOARD"', 'value=""')
        client = make_client(lambda r: httpx.Response(200, text=html))
        with self.assertRaises(leaderboards.LeaderboardError) as ctx:
            leaderboards.fetch_board(client, "code", page=0)
        self.assertIn("ViewState", str(ctx.exception))

    def test_malformed_partial_raises_leaderboard_error(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=BOARD_PAGE_HTML)
            return httpx.Response(200, text="<partial-response><broken")

        with self.assertRaises(leaderboards.LeaderboardError) as ctx:
            leaderboards.fetch_board(make_client(handler), "code", page=1)
        self.assertIn("malformed partial response", str(ctx.exception))

    def test_format_marks_own_entry(self) -> None:
        result = leaderboards.BoardResult(
            board="code",
            note=None,
            entries=[leaderboards.LeaderEntry(12, "ME", "ECE", "222", 38)],
        )
        text = leaderboards.format_board(result, own_roll="222")
        self.assertIn("<- you", text)

    def test_parse_daily_rows(self) -> None:
        entries = leaderboards.parse_rows(
            DAILY_BOARD_PAGE_HTML, daily=True
        )
        self.assertEqual([e.rank for e in entries], [1, 2])
        self.assertEqual([e.name for e in entries], ["USER ONE", "USER TWO"])
        self.assertEqual([e.score for e in entries], [56, 38])
        self.assertEqual(entries[0].branch, "IT")
        self.assertEqual(entries[0].registration, "St.Joseph's Institute of Technology, Chennai")

    def test_daily_board_posts_use_daily_table_id(self) -> None:
        seen: list[dict] = []

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=DAILY_BOARD_PAGE_HTML)
            body = parse_qs(request.read().decode())
            seen.append(body)
            first = body["j_id_40:statustbl_first"][0]
            fragment = DAILY_BOARD_PAGE2_FRAGMENT if first == "2" else ""
            partial = partial_fragment("j_id_40:statustbl", fragment)
            return httpx.Response(200, text=partial)

        result = self._fetch_small(make_client(handler), "dailychallenge")
        self.assertEqual([e.name for e in result.entries], [
            "USER ONE", "USER TWO", "USER THREE",
        ])
        self.assertIn("j_id_40:statustbl_pagination", seen[0])
        self.assertEqual(seen[0]["j_id_40:statustbl_first"][0], "2")

    def test_daily_recent_tab_activation_and_pagination(self) -> None:
        seen: list[tuple[str, dict]] = []

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=DAILY_BOARD_PAGE_HTML)
            body = parse_qs(request.read().decode())
            if "j_id_40_newTab" in body:
                seen.append(("tab", body))
                return httpx.Response(
                    200,
                    text=partial_fragment("j_id_40", DAILY_RECENT_PAGE_HTML),
                )
            seen.append(("page", body))
            first = body["j_id_40:recentstatustbl_first"][0]
            fragment = DAILY_RECENT_PAGE2_FRAGMENT if first == "2" else ""
            return httpx.Response(
                200,
                text=partial_fragment("j_id_40:recentstatustbl", fragment),
            )

        result = self._fetch_small(
            make_client(handler), "dailychallenge", ranking="recent"
        )
        self.assertEqual(result.ranking, "recent")
        self.assertEqual(
            [e.name for e in result.entries],
            ["RECENT ONE", "RECENT TWO", "RECENT THREE", "RECENT FOUR"],
        )
        self.assertEqual(
            [e.rank for e in result.entries], [1, 2, 3, 4]
        )
        self.assertEqual([k for k, _ in seen], ["tab", "page", "page"])
        tab = seen[0][1]
        self.assertEqual(tab["jakarta.faces.source"], ["j_id_40"])
        self.assertEqual(tab["j_id_40_newTab"], ["j_id_40:j_id_4i"])
        self.assertEqual(tab["j_id_40_contentLoad"], ["true"])
        self.assertEqual(tab["j_id_40_tabindex"], ["1"])
        self.assertEqual(tab["j_id_40_activeIndex"], ["1"])
        self.assertEqual(seen[1][1]["j_id_40:recentstatustbl_first"], ["2"])
        self.assertEqual(seen[2][1]["j_id_40:recentstatustbl_first"], ["4"])

    def test_daily_recent_single_page(self) -> None:
        posts: list[dict] = []

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=DAILY_BOARD_PAGE_HTML)
            body = parse_qs(request.read().decode())
            posts.append(body)
            if "j_id_40_newTab" in body:
                return httpx.Response(
                    200,
                    text=partial_fragment("j_id_40", DAILY_RECENT_PAGE_HTML),
                )
            return httpx.Response(
                200,
                text=partial_fragment(
                    "j_id_40:recentstatustbl", DAILY_RECENT_PAGE2_FRAGMENT
                ),
            )

        result = self._fetch_small(
            make_client(handler), "dailytest", ranking="recent", page=1
        )
        self.assertEqual(result.pages_fetched, 1)
        self.assertEqual(
            [e.name for e in result.entries], ["RECENT THREE", "RECENT FOUR"]
        )
        self.assertEqual(posts[1]["j_id_40:recentstatustbl_first"], ["2"])

    def test_recent_ranking_rejected_for_non_daily_or_unknown(self) -> None:
        client = make_client(lambda r: httpx.Response(500))
        with self.assertRaises(leaderboards.LeaderboardError):
            leaderboards.fetch_board(client, "code", ranking="recent")
        with self.assertRaises(leaderboards.LeaderboardError):
            leaderboards.fetch_board(
                client, "dailychallenge", ranking="bogus"
            )

    def test_cli_parser(self) -> None:
        args = cli.build_parser().parse_args(
            ["leaderboards", "--type", "mcq", "--all"]
        )
        self.assertEqual(args.func, cli.cmd_leaderboards)
        self.assertTrue(args.all)
        self.assertEqual(args.ranking, "all")
        for board in ("code", "mcq", "dailychallenge", "dailytest"):
            args = cli.build_parser().parse_args(["leaderboards", "--type", board])
            self.assertEqual(args.type, board)
        args = cli.build_parser().parse_args(
            ["leaderboards", "--type", "dailychallenge", "--ranking", "recent"]
        )
        self.assertEqual(args.ranking, "recent")


if __name__ == "__main__":
    unittest.main()
