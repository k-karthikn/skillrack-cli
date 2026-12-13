"""Offline JSF navigation-chain tests for problem browsing."""

from __future__ import annotations

import unittest
from urllib.parse import parse_qs

import httpx

from skillrack_cli import problems
from tests.fixtures_detail import DETAIL_HTML, LIST_HTML
from tests.fixtures_pages import CATEGORIES_HTML, SETS_HTML, TRACKS_HTML
from tests.support import make_client


class NavigationTests(unittest.TestCase):
    def test_full_chain_posts_buttons_with_latest_viewstate(self) -> None:
        posted: list[tuple[str, dict]] = []

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                assert request.url.path == problems.GROUP_PATH
                return httpx.Response(200, text=CATEGORIES_HTML)
            body = parse_qs(request.read().decode())
            posted.append((request.url.path, body))
            keys = set(body)
            if "pkglistform:cttbl:0:j_id_41" in keys:
                return httpx.Response(200, text=TRACKS_HTML)
            if "pkglistform:j_id_49:0:j_id_4h" in keys:
                return httpx.Response(200, text=SETS_HTML)
            if "cttbl:0:j_id_4u" in keys:
                return httpx.Response(200, text=LIST_HTML)
            if "pctbl:0:j_id_5w" in keys:
                return httpx.Response(200, text=DETAIL_HTML)
            return httpx.Response(500, text="unexpected POST")

        detail = problems.get_problem_detail(
            make_client(handler), 2, 0, 0, 0, program_id=9862
        )
        self.assertEqual(detail.program_id, 9866)
        paths = [path for path, _ in posted]
        self.assertEqual(
            paths,
            [problems.GROUP_PATH, problems.GROUP_PATH,
             problems.CODE_PROGRAM_PATH, problems.CODE_PROGRAM_PATH],
        )
        viewstates = [body["jakarta.faces.ViewState"][0] for _, body in posted]
        self.assertEqual(viewstates, ["VS-CAT", "VS-TRACK", "VS-SET", "VS-LIST"])
        # Only the clicked button is sent (JSF would queue every button
        # param present; the last would win -- the live 9866 bug).
        self.assertNotIn("pkglistform:cttbl:1:j_id_41", posted[0][1])
        self.assertNotIn("pctbl:1:j_id_5w", posted[3][1])

    def test_out_of_range_category_never_posts(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, text=CATEGORIES_HTML)

        with self.assertRaisesRegex(problems.ProblemsError, "category index 9"):
            problems.list_tracks(make_client(handler), 2, 9)

    def test_viewexpire_is_reported(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=CATEGORIES_HTML)
            return httpx.Response(
                302, headers={"Location": "/faces/viewexpire.xhtml"}
            )

        with self.assertRaisesRegex(problems.ProblemsError, "expired the view"):
            problems.list_tracks(make_client(handler), 2, 0)

    def test_level1_categories_come_from_codetutor(self) -> None:
        seen_paths: list[str] = []

        def handler(request: httpx.Request) -> httpx.Response:
            seen_paths.append(request.url.path)
            return httpx.Response(200, text=CATEGORIES_HTML)

        categories = problems.list_categories(make_client(handler), 1)
        self.assertEqual(len(categories), 2)
        self.assertEqual(seen_paths, [problems.GROUP_PATH])

    def test_detail_requires_exactly_one_selector(self) -> None:
        with self.assertRaises(problems.ProblemsError):
            problems.get_problem_detail(
                make_client(lambda r: httpx.Response(200, text=LIST_HTML)),
                2, 0, 0, 0,
            )


if __name__ == "__main__":
    unittest.main()
