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

    def test_find_problem_by_index_jumps_to_its_page(self) -> None:
        seen: list[dict] = []
        problem, view_state = problems.find_problem(
            make_client(_handler_factory(seen)), 2, 0, 0, 0, problem_index=4
        )
        self.assertEqual(problem.program_id, 105)
        self.assertEqual(view_state, "VS-P3")
        firsts = [b["pctbl_first"][0] for b in seen if "pctbl_first" in b]
        self.assertEqual(firsts, ["4"])  # skipped pages first=2

    def test_find_problem_by_index_page_zero_skips_paging(self) -> None:
        seen: list[dict] = []
        problem, view_state = problems.find_problem(
            make_client(_handler_factory(seen)), 2, 0, 0, 0, problem_index=1
        )
        self.assertEqual(problem.program_id, 102)
        self.assertEqual(view_state, "VS-P1")
        self.assertEqual([b for b in seen if "pctbl_first" in b], [])

    def test_list_problems_page_jumps_directly(self) -> None:
        seen: list[dict] = []
        items = problems.list_problems(
            make_client(_handler_factory(seen)), 2, 0, 0, 0, page=2
        )
        self.assertEqual([p.program_id for p in items], [105])
        firsts = [b["pctbl_first"][0] for b in seen if "pctbl_first" in b]
        self.assertEqual(firsts, ["4"])

    def test_out_of_range_page_and_index_raise(self) -> None:
        with self.assertRaises(problems.ProblemsError):
            problems.list_problems(
                make_client(_handler_factory([])), 2, 0, 0, 0, page=5
            )
        with self.assertRaises(problems.ProblemsError):
            problems.find_problem(
                make_client(_handler_factory([])), 2, 0, 0, 0, problem_index=99
            )


class ParallelPagingTests(unittest.TestCase):
    def _handler(self, seen: list[dict], *, bad_first_parallel=False):
        calls: dict[str, int] = {}

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=CATEGORIES_HTML)
            body = parse_qs(request.read().decode())
            keys = set(body)
            if "pctbl_first" in keys:
                seen.append(body)
                first = body["pctbl_first"][0]
                calls[first] = calls.get(first, 0) + 1
                if first == "2" and bad_first_parallel and calls[first] == 1:
                    return httpx.Response(
                        200, text=_partial(_fragment([102, 103]), "VS-BAD")
                    )
                if first == "2":
                    return httpx.Response(
                        200, text=_partial(_fragment([103, 104]), "VS-P2")
                    )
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

    def test_parallel_pages_reuse_first_view_state_and_keep_order(self) -> None:
        seen: list[dict] = []
        items = problems.list_problems(
            make_client(self._handler(seen)), 2, 0, 0, 0
        )
        self.assertEqual(
            [p.program_id for p in items], [101, 102, 103, 104, 105]
        )
        paging = [b for b in seen if "pctbl_first" in b]
        self.assertEqual(sorted(b["pctbl_first"][0] for b in paging), ["2", "4"])
        for body in paging:
            self.assertEqual(body["jakarta.faces.ViewState"], ["VS-P1"])

    def test_overlap_falls_back_to_sequential_pages(self) -> None:
        seen: list[dict] = []
        items = problems.list_problems(
            make_client(self._handler(seen, bad_first_parallel=True)), 2, 0, 0, 0
        )
        self.assertEqual(
            [p.program_id for p in items], [101, 102, 103, 104, 105]
        )
        first_two = [
            b for b in seen if b.get("pctbl_first") == ["2"]
        ]
        self.assertEqual(len(first_two), 2)  # parallel rejection + sequential retry


if __name__ == "__main__":
    unittest.main()
