"""Per-branch problem-list cache: hit, invalidation, bypass."""

from __future__ import annotations

import os
import tempfile
import unittest
from urllib.parse import parse_qs

import httpx

from skillrack import problems
from skillrack.problems import list_cache
from skillrack.solver.models import RunResult
from skillrack.solver.run import _run_result
from tests.fixtures_pages import CATEGORIES_HTML, SETS_HTML, TRACKS_HTML
from tests.support import make_client
from tests.test_problems_paging import _fragment, _page, _partial


def _handler(seen: list[httpx.Request]):
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.method == "GET":
            return httpx.Response(200, text=CATEGORIES_HTML)
        body = parse_qs(request.read().decode())
        keys = set(body)
        if "pkglistform:cttbl:0:j_id_41" in keys:
            return httpx.Response(200, text=TRACKS_HTML)
        if "pkglistform:j_id_49:0:j_id_4h" in keys:
            return httpx.Response(200, text=SETS_HTML)
        if "cttbl:0:j_id_4u" in keys:
            page = _page([101, 102], "VS-P1").replace(
                "rowCount:5", "rowCount:3"
            )
            return httpx.Response(200, text=page)
        if "pctbl_first" in keys:
            assert body["pctbl_first"] == ["2"]
            return httpx.Response(200, text=_partial(_fragment([103]), "VS-P2"))
        return httpx.Response(500, text="unexpected")

    return handler


class ListCacheTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self._old = os.environ.get("SKILLRACK_CONFIG_DIR")
        os.environ["SKILLRACK_CONFIG_DIR"] = self._tmp.name

    def tearDown(self) -> None:
        if self._old is None:
            os.environ.pop("SKILLRACK_CONFIG_DIR", None)
        else:
            os.environ["SKILLRACK_CONFIG_DIR"] = self._old
        self._tmp.cleanup()

    def test_second_call_hits_cache_and_invalidation_refetches(self) -> None:
        seen: list[httpx.Request] = []
        first = problems.list_problems_cached(
            make_client(_handler(seen)), 2, 0, 0, 0
        )
        self.assertEqual([p.program_id for p in first], [101, 102, 103])
        self.assertGreater(len(seen), 0)
        requests = len(seen)
        second = problems.list_problems_cached(
            make_client(_handler(seen)), 2, 0, 0, 0
        )
        self.assertEqual([p.program_id for p in second], [101, 102, 103])
        self.assertEqual(len(seen), requests)
        problems.clear_problem_list_cache()
        third = problems.list_problems_cached(
            make_client(_handler(seen)), 2, 0, 0, 0
        )
        self.assertEqual([p.program_id for p in third], [101, 102, 103])
        self.assertGreater(len(seen), requests)

    def test_single_page_request_bypasses_cache(self) -> None:
        seen: list[httpx.Request] = []
        items = problems.list_problems_cached(
            make_client(_handler(seen)), 2, 0, 0, 0, page=1
        )
        self.assertEqual([p.program_id for p in items], [103])
        self.assertIsNone(list_cache.load_cached_problem_list(2, 0, 0, 0))

    def test_corrupt_cache_entry_is_ignored(self) -> None:
        cache = list_cache._cache()
        cache.save(list_cache._key(2, 0, 0, 0), [{"bad": "row"}])
        self.assertIsNone(list_cache.load_cached_problem_list(2, 0, 0, 0))

    def test_successful_real_run_clears_cache_but_custom_run_keeps_it(self) -> None:
        items = [problems.Problem(0, "p", 101, None, "b")]
        list_cache.save_cached_problem_list(2, 0, 0, 0, items)
        _run_result(RunResult("ok", True, custom=True), ("in", "out"))
        self.assertIsNotNone(list_cache.load_cached_problem_list(2, 0, 0, 0))
        _run_result(RunResult("ok", True), None)
        self.assertIsNone(list_cache.load_cached_problem_list(2, 0, 0, 0))


if __name__ == "__main__":
    unittest.main()
