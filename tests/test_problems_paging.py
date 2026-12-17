"""Pagination tests: datagrid pages aggregated in order, deduped."""

from __future__ import annotations

import unittest
from urllib.parse import parse_qs

import httpx

from skillrack import problems
from tests.fixtures_pages import CATEGORIES_HTML, SETS_HTML, TRACKS_HTML
from tests.support import make_client, partial_fragment


def _card(pid: int, row: int) -> str:
    return (
        f'<div id="pctbl:{row}:j_id_5p" class="ui-card ui-widget">'
        f"<b>Problem {pid} (Id-{pid})</b><br>"
        f'Solved By <span class="ui label circular">10</span> Users<br>'
        f'<button id="pctbl:{row}:j_id_5w" name="pctbl:{row}:j_id_5w" '
        f'type="submit"><span>Solve</span></button></div>'
    )


def _page(ids: list[int], vs: str) -> str:
    cards = "".join(_card(pid, i) for i, pid in enumerate(ids))
    return (
        '<form id="pcform" method="post" action="/faces/candidate/codeprogram.xhtml">'
        f'<div id="pctbl">{cards}</div>'
        "<script>rows:2,rowCount:5,page:0</script>"
        '<input type="hidden" name="pcform_SUBMIT" value="1">'
        f'<input type="hidden" name="jakarta.faces.ViewState" value="{vs}">'
        "</form>"
    )


def _fragment(ids: list[int]) -> str:
    return "".join(_card(pid, i) for i, pid in enumerate(ids))


def _partial(fragment: str, vs: str) -> str:
    return partial_fragment("pctbl", fragment, vs)


def _handler_factory(seen: list[dict]):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(200, text=CATEGORIES_HTML)
        body = parse_qs(request.read().decode())
        seen.append(body)
        keys = set(body)
        if "pctbl_first" in keys:
            first = body["pctbl_first"][0]
            assert body["pctbl_pagination"] == ["true"]
            assert body["pctbl_skipChildren"] == ["true"]
            if first == "2":
                return httpx.Response(200, text=_partial(_fragment([103, 104]), "VS-P2"))
            if first == "4":
                return httpx.Response(200, text=_partial(_fragment([105]), "VS-P3"))
            return httpx.Response(500, text="bad first")
        if "pkglistform:cttbl:0:j_id_41" in keys:
            return httpx.Response(200, text=TRACKS_HTML)
        if "pkglistform:j_id_49:0:j_id_4h" in keys:
            return httpx.Response(200, text=SETS_HTML)
        if "cttbl:0:j_id_4u" in keys:
            return httpx.Response(200, text=_page([101, 102], "VS-P1"))
        return httpx.Response(500, text="unexpected")

    return handler


class PagingTests(unittest.TestCase):
    def test_paginator_info(self) -> None:
        self.assertEqual(problems.paginator_info(_page([101], "VS")), (2, 5))
        self.assertIsNone(problems.paginator_info("<p>none</p>"))

    def test_list_all_pages_in_order(self) -> None:
        seen: list[dict] = []
        items = problems.list_problems(
            make_client(_handler_factory(seen)), 2, 0, 0, 0
        )
        self.assertEqual([p.program_id for p in items], [101, 102, 103, 104, 105])

    def test_single_page(self) -> None:
        seen: list[dict] = []
        items = problems.list_problems(
            make_client(_handler_factory(seen)), 2, 0, 0, 0, page=1
        )
        self.assertEqual([p.program_id for p in items], [103, 104])

    def test_malformed_partial_raises_problems_error(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=CATEGORIES_HTML)
            body = parse_qs(request.read().decode())
            keys = set(body)
            if "pkglistform:cttbl:0:j_id_41" in keys:
                return httpx.Response(200, text=TRACKS_HTML)
            if "pkglistform:j_id_49:0:j_id_4h" in keys:
                return httpx.Response(200, text=SETS_HTML)
            if "cttbl:0:j_id_4u" in keys:
                return httpx.Response(200, text=_page([101, 102], "VS-P1"))
            if "pctbl_first" in keys:
                return httpx.Response(200, text="<partial-response><broken")
            return httpx.Response(500, text="unexpected")

        with self.assertRaises(problems.ProblemsError) as ctx:
            problems.list_problems(make_client(handler), 2, 0, 0, 0)
        self.assertIn("malformed partial response", str(ctx.exception))

    def test_zero_page_size_raises_instead_of_looping(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=CATEGORIES_HTML)
            body = parse_qs(request.read().decode())
            keys = set(body)
            if "pkglistform:cttbl:0:j_id_41" in keys:
                return httpx.Response(200, text=TRACKS_HTML)
            if "pkglistform:j_id_49:0:j_id_4h" in keys:
                return httpx.Response(200, text=SETS_HTML)
            if "cttbl:0:j_id_4u" in keys:
                page = _page([101, 102], "VS-P1").replace("rows:2", "rows:0")
                return httpx.Response(200, text=page)
            return httpx.Response(500, text="unexpected")

        with self.assertRaises(problems.ProblemsError):
            problems.list_problems(make_client(handler), 2, 0, 0, 0)

    def test_find_problem_on_last_page(self) -> None:
        seen: list[dict] = []
        problem, view_state = problems.find_problem(
            make_client(_handler_factory(seen)), 2, 0, 0, 0, program_id=105
        )
        self.assertEqual(problem.program_id, 105)
        self.assertEqual(view_state, "VS-P3")


if __name__ == "__main__":
    unittest.main()
