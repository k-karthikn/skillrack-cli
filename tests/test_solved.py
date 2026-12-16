"""View Solved tests: parser + read-only Show post (never Check Pending)."""

from __future__ import annotations

import unittest
from urllib.parse import parse_qs

import httpx

from skillrack import cli, problems
from tests.fixtures_solved import SOLVED_PAGE_HTML, SOLVED_TRACKS_HTML
from tests.support import make_client


class ParseSolvedTests(unittest.TestCase):
    def test_rows_and_total(self) -> None:
        total, rows = problems.parse_solved(SOLVED_TRACKS_HTML)
        self.assertEqual(total, 121)
        self.assertEqual(
            [(r.title, r.count) for r in rows],
            [("Backtracking SET - 001", 1), ("Cognizant CTS 35 PROGRAMS", 34)],
        )


class FetchSolvedTests(unittest.TestCase):
    def test_post_never_sends_check_pending(self) -> None:
        seen: list[dict] = []

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=SOLVED_PAGE_HTML)
            body = parse_qs(request.read().decode(), keep_blank_values=True)
            seen.append(body)
            return httpx.Response(200, text=SOLVED_TRACKS_HTML)

        result = problems.fetch_solved(make_client(handler), "tracks")
        self.assertEqual(result.total, 121)
        self.assertEqual(len(result.rows), 2)
        body = seen[0]
        self.assertEqual(body["solcnt:j_id_3k_input"], ["tr"])
        self.assertIn("solcnt:j_id_3o", body)
        # State-changing Check Pending inputs must never be posted.
        self.assertFalse(any("j_id_43" in key for key in body))

    def test_bad_kind_rejected(self) -> None:
        with self.assertRaises(ValueError):
            problems.fetch_solved(
                make_client(lambda r: httpx.Response(200, text=SOLVED_PAGE_HTML)),
                "bogus",
            )

    def test_missing_selector_form_raises_problems_error(self) -> None:
        client = make_client(lambda r: httpx.Response(200, text="<div>no form</div>"))
        with self.assertRaises(problems.ProblemsError):
            problems.fetch_solved(client, "tracks")

    def test_missing_viewstate_raises_problems_error(self) -> None:
        html = SOLVED_PAGE_HTML.replace("jakarta.faces.ViewState", "other")
        client = make_client(lambda r: httpx.Response(200, text=html))
        with self.assertRaises(problems.ProblemsError) as ctx:
            problems.fetch_solved(client, "tracks")
        self.assertIn("ViewState", str(ctx.exception))


class SolvedCliTests(unittest.TestCase):
    def test_parser(self) -> None:
        args = cli.build_parser().parse_args(
            ["problems", "solved", "--type", "tutorials"]
        )
        self.assertEqual(args.func, cli.cmd_problems_solved)
        self.assertEqual(args.type, "tutorials")


if __name__ == "__main__":
    unittest.main()
