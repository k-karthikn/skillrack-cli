"""Leaderboard tests: parsing, paging posts, own-entry marker, CLI parse."""

from __future__ import annotations

import unittest
import unittest.mock
from urllib.parse import parse_qs

import httpx

from skillrack import cli, leaderboards
from skillrack.leaderboards import board as leaderboard_board
from tests.fixtures_leaderboard import BOARD_PAGE2_FRAGMENT, BOARD_PAGE_HTML
from tests.support import make_client, partial_fragment


def _partial(fragment: str) -> str:
    return partial_fragment("statustbl", fragment)


class LeaderboardTests(unittest.TestCase):
    def test_parse_first_page_ranks(self) -> None:
        entries = leaderboards.parse_rows(BOARD_PAGE_HTML, first=0)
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

        result = leaderboards.fetch_board(
            make_client(handler), "code", rows_per_page=2
        )
        self.assertEqual([e.rank for e in result.entries], [1, 2, 3])
        self.assertEqual(seen[0]["statustbl_pagination"], ["true"])
        self.assertEqual(seen[0]["statustbl_first"], ["2"])
        self.assertIn("Last updated on:", result.note or "")

    def test_repeated_page_stops_pagination(self) -> None:
        posts: list[str] = []
        fragment = (
            '<tr data-ri="0"><td>USER THREE</td><td>CSE</td><td>333</td>'
            "<td>5</td></tr>"
            '<tr data-ri="1"><td>USER FOUR</td><td>CSE</td><td>444</td>'
            "<td>4</td></tr>"
        )

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=BOARD_PAGE_HTML)
            body = parse_qs(request.read().decode())
            posts.append(body["statustbl_first"][0])
            return httpx.Response(200, text=_partial(fragment))

        result = leaderboards.fetch_board(
            make_client(handler), "code", rows_per_page=2
        )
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
                f'<tr data-ri="0"><td>USER {first}</td><td>IT</td>'
                f"<td>{first}</td><td>1</td></tr>"
            )
            return httpx.Response(200, text=_partial(fragment))

        with unittest.mock.patch.object(leaderboard_board, "MAX_BOARD_PAGES", 2):
            result = leaderboards.fetch_board(
                make_client(handler), "code", rows_per_page=2
            )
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

    def test_cli_parser(self) -> None:
        args = cli.build_parser().parse_args(
            ["leaderboards", "--type", "mcq", "--all"]
        )
        self.assertEqual(args.func, cli.cmd_leaderboards)
        self.assertTrue(args.all)


if __name__ == "__main__":
    unittest.main()
