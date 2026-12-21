"""Crawler + catalogue cache tests (mocked transport, temp dirs)."""

from __future__ import annotations

import json
import tempfile
import time
import unittest
from pathlib import Path
from urllib.parse import parse_qs

import httpx

from skillrack import problems
from skillrack.problems.cache import CatalogueCache
from tests.fixtures_detail import LIST_HTML
from tests.fixtures_pages import SETS_HTML
from tests.support import make_client

CATS_HTML = """
<form id="pkglistform" method="post" action="/faces/candidate/codeprogramgroup.xhtml">
<div id="pkglistform:cttbl:0:j_id_3u" class="ui-card ui-widget">
<div class="ui header black">Cat Zero</div><p>d</p>
<button id="pkglistform:cttbl:0:j_id_41" name="pkglistform:cttbl:0:j_id_41" type="submit"><span>Show</span></button></div>
<div id="pkglistform:cttbl:1:j_id_3u" class="ui-card ui-widget">
<div class="ui header black">Cat One</div><p>d</p>
<button id="pkglistform:cttbl:1:j_id_41" name="pkglistform:cttbl:1:j_id_41" type="submit"><span>Show</span></button></div>
<input type="hidden" name="pkglistform_SUBMIT" value="1">
<input type="hidden" name="jakarta.faces.ViewState" value="VS-C">
</form>
"""

TRACKS_HTML = """
<form id="pkglistform" method="post" action="/faces/candidate/codeprogramgroup.xhtml">
<div id="pkglistform:j_id_49:0:j_id_4a" class="ui-card ui-widget">
<div class="ui header black">Track Zero</div><p>d</p>
<button id="pkglistform:j_id_49:0:j_id_4h" name="pkglistform:j_id_49:0:j_id_4h" type="submit"><span>Show</span></button></div>
<input type="hidden" name="pkglistform_SUBMIT" value="1">
<input type="hidden" name="jakarta.faces.ViewState" value="VS-T">
</form>
"""


def _handler(fail_cat1: bool = False):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(200, text=CATS_HTML)
        keys = set(parse_qs(request.read().decode()))
        if "pkglistform:cttbl:1:j_id_41" in keys and fail_cat1:
            return httpx.Response(500, text="boom")
        if keys & {"pkglistform:cttbl:0:j_id_41", "pkglistform:cttbl:1:j_id_41"}:
            return httpx.Response(200, text=TRACKS_HTML)
        if "pkglistform:j_id_49:0:j_id_4h" in keys:
            return httpx.Response(200, text=SETS_HTML)
        if "cttbl:0:j_id_4u" in keys:
            return httpx.Response(200, text=LIST_HTML)
        return httpx.Response(500, text="unexpected")

    return handler


class CrawlTests(unittest.TestCase):
    def test_complete_crawl_structure_and_dedupe(self) -> None:
        result = problems.crawl_catalogue(make_client(_handler()), [2])
        self.assertTrue(result.complete)
        self.assertEqual(result.failures, [])
        # Same set/problems reached via both categories -> deduped.
        self.assertEqual(result.duplicates_skipped, 2)
        level = result.data["levels"][0]
        self.assertEqual(level["level"], 2)
        self.assertEqual(len(level["categories"]), 2)
        first_set = level["categories"][0]["tracks"][0]["sets"][0]
        self.assertEqual(
            [p["program_id"] for p in first_set["problems"]], [9862, 9863]
        )

    def test_partial_failure_recorded_not_fatal(self) -> None:
        result = problems.crawl_catalogue(
            make_client(_handler(fail_cat1=True)), [2]
        )
        self.assertFalse(result.complete)
        self.assertEqual(len(result.failures), 1)
        self.assertIn("Cat One", result.failures[0])
        level = result.data["levels"][0]
        self.assertEqual(len(level["categories"]), 1)

    def test_caps_truncate(self) -> None:
        result = problems.crawl_catalogue(
            make_client(_handler()), [2], max_problems=1
        )
        self.assertFalse(result.complete)

    def test_workers_below_one_rejected(self) -> None:
        with self.assertRaises(problems.ProblemsError):
            problems.crawl_catalogue(make_client(_handler()), [2], workers=0)


TWO_SETS_HTML = """
<form id="codetracks" method="post" action="/faces/candidate/codeprogram.xhtml">
<div id="cttbl:0:j_id_4s" class="ui-card ui-widget">
  <b>SET ZERO</b><br>Language: <span>C</span><br>Challenges Count: <span>2</span><br>
  <button id="cttbl:0:j_id_4u" name="cttbl:0:j_id_4u" type="submit"><span>View</span></button>
</div>
<div id="cttbl:1:j_id_4s" class="ui-card ui-widget">
  <b>SET ONE</b><br>Language: <span>C</span><br>Challenges Count: <span>1</span><br>
  <button id="cttbl:1:j_id_4u" name="cttbl:1:j_id_4u" type="submit"><span>View</span></button>
</div>
<input type="hidden" name="codetracks_SUBMIT" value="1">
<input type="hidden" name="jakarta.faces.ViewState" value="VS-SET">
</form>
"""

SET_ONE_LIST = LIST_HTML.replace("(Id-9862)", "(Id-9868)").replace(
    "(Id-9863)", "(Id-9869)"
)


def _two_sets_handler(fail_set_one: bool = False):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(200, text=CATS_HTML)
        keys = set(parse_qs(request.read().decode()))
        if "pkglistform:cttbl:1:j_id_41" in keys:
            return httpx.Response(200, text=TRACKS_HTML)
        if "pkglistform:cttbl:0:j_id_41" in keys:
            return httpx.Response(200, text=TRACKS_HTML)
        if any(k.startswith("pkglistform:j_id_49:") for k in keys):
            return httpx.Response(200, text=TWO_SETS_HTML)
        if "cttbl:0:j_id_4u" in keys:
            return httpx.Response(200, text=LIST_HTML)
        if "cttbl:1:j_id_4u" in keys:
            if fail_set_one:
                return httpx.Response(500, text="boom")
            return httpx.Response(200, text=SET_ONE_LIST)
        return httpx.Response(500, text="unexpected")

    return handler


class ParallelCrawlTests(unittest.TestCase):
    def test_parallel_matches_sequential_result_and_order(self) -> None:
        seq = problems.crawl_catalogue(
            make_client(_two_sets_handler()), [2], workers=1
        )
        par = problems.crawl_catalogue(
            make_client(_two_sets_handler()), [2], workers=4
        )
        self.assertTrue(seq.complete and par.complete)
        self.assertEqual(par.data["levels"], seq.data["levels"])
        sets = par.data["levels"][0]["categories"][0]["tracks"][0]["sets"]
        self.assertEqual(
            [[p["program_id"] for p in s["problems"]] for s in sets],
            [[9862, 9863], [9868, 9869]],
        )

    def test_parallel_set_failure_is_recorded_not_fatal(self) -> None:
        result = problems.crawl_catalogue(
            make_client(_two_sets_handler(fail_set_one=True)),
            [2], max_sets=2, workers=4,
        )
        self.assertFalse(result.complete)
        self.assertEqual(len(result.failures), 1)
        self.assertIn("SET ONE", result.failures[0])
        sets = result.data["levels"][0]["categories"][0]["tracks"][0]["sets"]
        self.assertEqual([s["title"] for s in sets], ["SET ZERO"])


class CacheTests(unittest.TestCase):
    def test_roundtrip_and_ttl(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cache = CatalogueCache(Path(tmp), ttl_seconds=60)
            self.assertIsNone(cache.load("k"))
            cache.save("k", {"a": 1})
            self.assertEqual(cache.load("k"), {"a": 1})
            self.assertIsNone(cache.load("other"))
            path = cache._path("k")
            payload = json.loads(path.read_text(encoding="utf-8"))
            payload["saved_at"] = time.time() - 3600
            path.write_text(json.dumps(payload), encoding="utf-8")
            self.assertIsNone(cache.load("k"))


if __name__ == "__main__":
    unittest.main()
