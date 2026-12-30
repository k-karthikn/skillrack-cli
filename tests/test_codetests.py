"""Scheduled code-test parsers + full httpx flow (mock transport)."""

from __future__ import annotations

import unittest
from unittest import mock
from urllib.parse import parse_qs

import httpx

from skillrack import Skillrack, codetests
from tests.fixtures_codetests import (
    CODE_COMPLETE_HTML,
    CODE_HOME_HTML,
    CODE_INSTRUCTIONS_HTML,
    CODE_MCQ_HOME_HTML,
    CODE_MCQ_INSTRUCTIONS_HTML,
    CODE_MULTI_HOME_HTML,
    CODE_RESUME_INSTRUCTIONS_HTML,
    PNG_BYTES,
    editor_html,
    landing_html,
    save_xml,
    success_xml,
)
from tests.support import make_client

TA = "ztddyzl1798203181105"
SAVE_BTN = "j_id_71"
RUN_BTN = "j_id_72"


class ParseCodeTests(unittest.TestCase):
    def test_scheduled_list(self) -> None:
        tests = codetests.parse_scheduled_tests(CODE_HOME_HTML)
        self.assertEqual(len(tests), 1)
        self.assertEqual(tests[0].title, "(Very Easy) Programming Test - 1434")
        self.assertEqual(tests[0].ref_id, 15070268)
        self.assertEqual(tests[0].take_button, "examtbl:0:j_id_47")
        self.assertIn("2-Jan-2027 12:00", tests[0].window or "")
        self.assertEqual(codetests.parse_scheduled_tests("<div>nothing</div>"), [])
        multi = codetests.parse_scheduled_tests(CODE_MULTI_HOME_HTML)
        self.assertEqual(len(multi), 2)
        self.assertEqual(
            [t.title for t in multi],
            [
                "(Very Easy) Programming Test - 1434",
                "PseudoCode 003 Infy CAPGEMINI TCS-NQT ACCENTURE",
            ],
        )
        self.assertEqual([t.ref_id for t in multi], [15070070, 21824350])

    def test_instructions(self) -> None:
        info = codetests.parse_instructions(CODE_INSTRUCTIONS_HTML)
        self.assertEqual(info.test_id, 29832)
        self.assertEqual(info.time_remaining, "30 mins")
        self.assertEqual(info.total_challenges, 2)
        self.assertEqual(info.start_button, "j_id_3i:j_id_4k")

    def test_rejects_mcq_and_resume(self) -> None:
        with self.assertRaises(codetests.CodeTestError):
            codetests.parse_instructions(CODE_MCQ_INSTRUCTIONS_HTML)
        with self.assertRaises(codetests.CodeTestError):
            codetests.parse_instructions(CODE_RESUME_INSTRUCTIONS_HTML)

    def test_challenge_and_proceed_next(self) -> None:
        challenge = codetests.parse_challenge(landing_html(12114, "Alternate"))
        self.assertEqual(challenge.program_id, 12114)
        self.assertEqual(challenge.title, "Alternate")
        self.assertEqual(challenge.captcha_png, PNG_BYTES)
        self.assertEqual(challenge.time_limit_ms, 50)
        self.assertEqual(challenge.form_action, "/faces/candidate/codetest.xhtml")
        button, onclick = codetests.parse_proceed_next(
            success_xml("j_id_54").split("<![CDATA[")[1].split("]]>")[0]
        )
        self.assertEqual(button, "j_id_54")
        self.assertEqual(onclick, "")


def _flow_client() -> tuple[httpx.Client, list[dict]]:
    seen: list[dict] = []
    stage = {"step": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        body = parse_qs(request.read().decode())
        seen.append(body)
        if request.method == "GET":
            return httpx.Response(200, text=CODE_HOME_HTML)
        if "examtbl:0:j_id_47" in body:
            return httpx.Response(200, text=CODE_INSTRUCTIONS_HTML)
        if "j_id_3i:j_id_4k" in body:
            return httpx.Response(200, text=landing_html(12114, "Alternate"))
        if "capval" in body:
            return httpx.Response(200, text=editor_html(TA, SAVE_BTN, RUN_BTN))
        source = body.get("jakarta.faces.source", [""])[0]
        if source == SAVE_BTN:
            return httpx.Response(200, text=save_xml())
        if source == RUN_BTN:
            if stage["step"] == 0:
                stage["step"] = 1
                return httpx.Response(200, text=success_xml("j_id_54"))
            return httpx.Response(200, text=success_xml("j_id_59"))
        if "j_id_54" in body:
            return httpx.Response(200, text=landing_html(12115, "Tenth Digit"))
        if "j_id_59" in body:
            return httpx.Response(200, text=CODE_COMPLETE_HTML)
        raise AssertionError(f"unexpected request: {body}")

    return make_client(handler), seen


SOLUTIONS = {12114: "print('a')  # first", 12115: "print('b')  # second"}


class SolveCodeTestFlow(unittest.TestCase):
    def test_full_two_challenge_flow(self) -> None:
        client, seen = _flow_client()
        with mock.patch(
            "skillrack.solver.captcha_entry.solve_captcha_png", return_value=48
        ) as decode:
            outcomes = codetests.solve_test(client, solutions=SOLUTIONS)
        self.assertEqual([o.program_id for o in outcomes], [12114, 12115])
        self.assertTrue(all(o.result.success for o in outcomes))
        self.assertEqual(decode.call_count, 2)
        captchas = [b["capval"] for b in seen if "capval" in b]
        self.assertEqual(captchas, [["48"], ["48"]])
        runs = [b for b in seen if b.get("jakarta.faces.source") == [RUN_BTN]]
        self.assertEqual(len(runs), 2)
        self.assertEqual(runs[0]["langs_input"], ["7"])
        self.assertIn("print('a')", runs[0][TA][0])
        self.assertNotIn("mp1", runs[0])
        self.assertNotIn("mp1", runs[1])

    def test_unknown_program_fails_before_captcha(self) -> None:
        client, seen = _flow_client()
        with (
            mock.patch(
                "skillrack.solver.captcha_entry.solve_captcha_png", return_value=48
            ) as decode,
            self.assertRaises(codetests.CodeTestError) as ctx,
        ):
            codetests.solve_test(client, solutions={999: "print(1)"})
        self.assertIn("no solution for ProgramID 12114", str(ctx.exception))
        self.assertEqual(decode.call_count, 0)
        self.assertFalse(any("capval" in body for body in seen))

    def test_no_solutions_supplied_fails_before_any_request(self) -> None:
        client, seen = _flow_client()
        with self.assertRaises(codetests.CodeTestError) as ctx:
            codetests.solve_test(client)
        self.assertIn("no solutions supplied", str(ctx.exception))
        self.assertEqual(seen, [])

    def test_read_only_list_and_facade(self) -> None:
        client, _ = _flow_client()
        tests = codetests.list_scheduled(client)
        self.assertEqual([t.ref_id for t in tests], [15070268])
        self.assertEqual(Skillrack(client).scheduled_code_tests()[0].index, 0)

    def test_mcq_list_is_not_confused_with_code(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=CODE_MCQ_HOME_HTML)
            return httpx.Response(200, text=CODE_MCQ_INSTRUCTIONS_HTML)

        client = make_client(handler)
        with self.assertRaises(codetests.CodeTestError) as ctx:
            codetests.take_test(client)
        self.assertIn("MCQ test", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
