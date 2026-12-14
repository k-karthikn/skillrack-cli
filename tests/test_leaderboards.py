"""Leaderboard tests: parsing, paging posts, own-entry marker, CLI parse."""

from __future__ import annotations

import unittest
from urllib.parse import parse_qs

import httpx

from skillrack_cli import cli, leaderboards
from tests.fixtures_leaderboard import BOARD_PAGE2_FRAGMENT, BOARD_PAGE_HTML
from tests.support import make_client

VS_UPDATE = "j_id__v_0:jakarta.faces.ViewState:1"


def _partial(fragment: str) -> str:
    return (
        '<?xml version="1.0"?><partial-response><changes>'
        f'<update id="statustbl"><![CDATA[{fragment}]]></update>'
        f'<update id="{VS_UPDATE}"><![CDATA[VS2]]></update>'
        "</changes></partial-response>"
    )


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
