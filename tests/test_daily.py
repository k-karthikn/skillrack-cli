"""Daily Challenge/Test core tests (mock transport; no network/state)."""

from __future__ import annotations

import unittest
from unittest import mock
from urllib.parse import parse_qs

import httpx

from skillrack import Skillrack, daily
from tests.fixtures_daily import (
    DAILY_COMPLETED_HTML,
    DAILY_DETAIL_HTML,
    DAILY_EDITOR_HTML,
    DAILY_GATE_HTML,
)
from tests.support import VS_UPDATE, make_client
from tests.support import partial_xml as _partial


class ParseDailyTests(unittest.TestCase):
    def test_challenge_detail(self) -> None:
        program = daily.parse_daily(DAILY_DETAIL_HTML, "dc")
        self.assertEqual(program.kind, "DC")
        self.assertEqual(program.label, "Daily Challenge")
        self.assertFalse(program.completed)
        self.assertEqual(program.program_id, 8400)
        self.assertEqual(program.title, "Leap Year from Y1 to Y2")
        self.assertEqual(program.time_limit_ms, 4000)
        self.assertTrue(program.captcha_present)
        self.assertIn("Y1", program.statement)

    def test_gate_raises_not_eligible(self) -> None:
        with self.assertRaises(daily.DailyNotEligible) as ctx:
            daily.parse_daily(DAILY_GATE_HTML, "DT")
        self.assertEqual((ctx.exception.required, ctx.exception.solved), (600, 512))
        self.assertIn("512/600", str(ctx.exception))

    def test_completed_card(self) -> None:
        program = daily.parse_daily(DAILY_COMPLETED_HTML, "DC")
        self.assertTrue(program.completed)
        self.assertIsNone(program.program_id)

    def test_kind_validation_and_path(self) -> None:
        self.assertEqual(
            daily.daily_path("dt"), "/faces/candidate/dailychallenge.xhtml?k=DT"
        )
        with self.assertRaises(daily.DailyError):
            daily.daily_path("XX")


class OpenDailyTests(unittest.TestCase):
    def test_captcha_post_unlocks_dynamic_editor(self) -> None:
        seen: list[dict] = []

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=DAILY_DETAIL_HTML)
            body = parse_qs(request.read().decode())
            seen.append(body)
            self.assertEqual(body["capval"], ["48"])
            return httpx.Response(200, text=DAILY_EDITOR_HTML)

        editor = daily.open_daily(make_client(handler), "DC", captcha_answer=48)
        self.assertEqual(editor.kind, "free")
        self.assertEqual(editor.code_field, "nzqydny1797758772869")
        self.assertEqual(editor.save_button, "j_id_98")
        self.assertEqual(editor.run_button, "j_id_99")
        self.assertEqual(editor.snapshot_poll, "snappoll")
        self.assertEqual(
            editor.snapshot_execute, "nzqydny1797758772869,snappoll"
        )
        self.assertEqual(seen[0]["code_SUBMIT"], ["1"])

    def test_completed_refuses_to_open(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, text=DAILY_COMPLETED_HTML)

        with self.assertRaises(daily.DailyCompleted):
            daily.open_daily(make_client(handler), "DT", captcha_answer=1)

    def test_gate_propagates(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, text=DAILY_GATE_HTML)

        with self.assertRaises(daily.DailyNotEligible):
            daily.get_daily(make_client(handler), "DC")


class DailyFacadeTests(unittest.TestCase):
    def test_daily_and_open_daily(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=DAILY_DETAIL_HTML)
            return httpx.Response(200, text=DAILY_EDITOR_HTML)

        site = Skillrack(make_client(handler))
        self.assertEqual(site.daily("DT").program_id, 8400)
        editor = site.open_daily("DT", captcha_answer=48)
        self.assertEqual(editor.code_field, "nzqydny1797758772869")

    def test_solve_daily_runs_through_generated_field(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=DAILY_DETAIL_HTML)
            body = parse_qs(request.read().decode())
            if "capval" in body:
                return httpx.Response(200, text=DAILY_EDITOR_HTML)
            source = body.get("jakarta.faces.source", [""])[0]
            if source in {"snappoll", "j_id_99"}:
                return httpx.Response(
                    200,
                    text=_partial({"progresspanel": "Please wait...", VS_UPDATE: "VS2"}),
                )
            return httpx.Response(
                200,
                text=_partial({
                    "progresspanel": (
                        "Great! Your code has passed. SUCCESS "
                        "Congratulations! Your Code has passed."
                    ),
                    VS_UPDATE: "VS3",
                }),
            )

        site = Skillrack(make_client(handler))
        with mock.patch("skillrack.solver.run.time.sleep"):
            result = site.solve_daily(
                "DC", code="int main(){}", captcha_answer=48
            )
        self.assertTrue(result.success)


if __name__ == "__main__":
    unittest.main()
