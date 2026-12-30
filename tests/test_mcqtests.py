"""MCQ catalogue parsers and httpx read-only flow (mock transport)."""

from __future__ import annotations

import unittest
from urllib.parse import parse_qs

import httpx

from skillrack import Skillrack, mcqtests
from tests.fixtures_mcqtests import (
    CATALOG_P1,
    CATALOG_P2,
    MCQ_END_HTML,
    MCQ_EXAM_HTML,
    MCQ_INSTRUCTIONS_HTML,
    MCQ_TERMS_HTML,
)
from tests.support import make_client, partial_fragment, partial_xml

GRID_ID = "j_id_3w:j_id_3x"


def _catalog_client() -> tuple[httpx.Client, list[dict]]:
    seen: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = parse_qs(request.read().decode())
        seen.append(body)
        if request.method == "GET":
            return httpx.Response(200, text=CATALOG_P1)
        if body.get("j_id_3k:options") == ["f"]:
            return httpx.Response(200, text=CATALOG_P1)
        if body.get(f"{GRID_ID}_first") == ["2"]:
            return httpx.Response(200, text=partial_fragment(GRID_ID, CATALOG_P2))
        raise AssertionError(f"unexpected POST: {sorted(body)}")

    return make_client(handler), seen


class McqCatalogueTests(unittest.TestCase):
    def test_category_codes(self) -> None:
        self.assertEqual(mcqtests.category_code("f"), "f")
        self.assertEqual(mcqtests.category_code("Flash Test"), "f")
        self.assertEqual(mcqtests.category_code(" company specific "), "c")
        with self.assertRaises(mcqtests.McqTestError):
            mcqtests.category_code("unknown")

    def test_parse_page(self) -> None:
        self.assertEqual(mcqtests.parse_row_count(CATALOG_P1), (2, 4))
        cards = mcqtests.parse_catalogue_page(CATALOG_P1, "f")
        self.assertEqual([c.row for c in cards], [0, 1])
        self.assertEqual(cards[0].title, "CHAIN RULE - 001")
        self.assertEqual(cards[0].level, "Easy")
        self.assertEqual(cards[0].duration_mins, 10)
        self.assertEqual(cards[0].schedule_button, f"{GRID_ID}:0:j_id_49")
        self.assertTrue(cards[0].description.startswith("Contains 10 questions"))
        self.assertEqual(mcqtests.parse_catalogue_page("<div/>", "f"), [])

    def test_fetch_all_pages(self) -> None:
        client, seen = _catalog_client()
        cards = mcqtests.fetch_catalogue(client, "f")
        self.assertEqual([c.row for c in cards], [0, 1, 2, 3])
        self.assertEqual([c.page for c in cards], [0, 0, 1, 1])
        self.assertEqual(cards[3].title, "BLOOD RELATIONSHIP-FL-001")
        self.assertEqual(seen[1]["j_id_3k:options"], ["f"])
        self.assertEqual(seen[2]["jakarta.faces.partial.ajax"], ["true"])
        self.assertEqual(seen[2][f"{GRID_ID}_first"], ["2"])
        self.assertEqual(seen[2][f"{GRID_ID}_rows"], ["2"])

    def test_fetch_single_page_and_bad_page(self) -> None:
        client, _ = _catalog_client()
        cards = mcqtests.fetch_catalogue(client, "Flash Test", page=1)
        self.assertEqual([c.row for c in cards], [2, 3])
        with self.assertRaises(mcqtests.McqTestError):
            mcqtests.fetch_catalogue(client, "f", page=2)

    def test_facade(self) -> None:
        client, _ = _catalog_client()
        site = Skillrack(client)
        self.assertEqual(len(site.mcq_catalogue("f")), 4)

    def test_fetch_with_renamed_component_ids(self) -> None:
        page1 = (
            CATALOG_P1.replace("j_id_3k", "j_id_9k")
            .replace("j_id_3w", "j_id_8w")
            .replace("j_id_3x", "j_id_8x")
            .replace("j_id_49", "j_id_51")
            .replace("j_id_40", "j_id_52")
        )
        page2 = (
            CATALOG_P2.replace("j_id_3k", "j_id_9k")
            .replace("j_id_3w", "j_id_8w")
            .replace("j_id_3x", "j_id_8x")
            .replace("j_id_49", "j_id_51")
            .replace("j_id_40", "j_id_52")
        )

        def handler(request: httpx.Request) -> httpx.Response:
            from urllib.parse import parse_qs

            body = parse_qs(request.read().decode())
            if request.method == "GET":
                return httpx.Response(200, text=page1)
            if any(k.endswith(":options") for k in body):
                self.assertEqual(body["j_id_9k:options"], ["f"])
                return httpx.Response(200, text=page1)
            if body.get("j_id_8w:j_id_8x_first") == ["2"]:
                return httpx.Response(
                    200, text=partial_fragment("j_id_8w:j_id_8x", page2)
                )
            raise AssertionError(f"unexpected POST: {sorted(body)}")

        cards = mcqtests.fetch_catalogue(make_client(handler), "f")
        self.assertEqual(
            [c.title for c in cards],
            [
                "CHAIN RULE - 001",
                "PARA JUMBLES-FL-001",
                "SPOT THE ERROR-FL-001",
                "BLOOD RELATIONSHIP-FL-001",
            ],
        )

    def test_instructions_and_question_discovery(self) -> None:
        info = mcqtests.parse_mcq_instructions(MCQ_INSTRUCTIONS_HTML)
        self.assertEqual(info.title, "CHAIN RULE - 001")
        self.assertEqual(info.duration_mins, 10)
        self.assertEqual(info.start_button, "z9:start")
        self.assertEqual(info.terms_button, "z9:t1")
        state = mcqtests.parse_exam_state(MCQ_EXAM_HTML)
        question = state["question"]
        self.assertEqual(state["total"], 2)
        self.assertEqual(question.text, "What is 2+2?")
        self.assertEqual(
            [(o.value, o.label) for o in question.options],
            [("101", "3"), ("102", "4")],
        )
        self.assertEqual(question.radio_name, "qlist_tbl:0:SelAnswerRadiobox")
        self.assertEqual(question.clear_button, "qlist_tbl:0:clear")


class ExamFlowTests(unittest.TestCase):
    def test_accept_terms_payload_browser_shape(self) -> None:
        seen: list[dict] = []

        def handler(request: httpx.Request) -> httpx.Response:
            from urllib.parse import parse_qs

            body = parse_qs(request.read().decode())
            seen.append(body)
            start = '<input id="z:start" type="submit" value="Start Test" />'
            return httpx.Response(
                200,
                text=partial_xml(
                    {
                        "j_id_51:startbtn": start,
                        "j_id__v:jakarta.faces.ViewState:1": "VS-NEW",
                    }
                ),
            )

        client = make_client(handler)
        fragment = mcqtests.accept_terms(client, MCQ_TERMS_HTML, "j_id_51:j_id_60")
        self.assertIn("Start Test", fragment)
        body = seen[0]
        self.assertEqual(body["j_id_51:j_id_60_input"], ["on"])
        self.assertEqual(body["jakarta.faces.source"], ["j_id_51:j_id_60"])
        self.assertEqual(body["jakarta.faces.partial.execute"], ["j_id_51:j_id_60"])
        self.assertEqual(body["jakarta.faces.partial.render"], ["j_id_51:startbtn"])
        self.assertEqual(body["jakarta.faces.behavior.event"], ["valueChange"])
        self.assertEqual(body["jakarta.faces.partial.event"], ["change"])
        self.assertEqual(body["j_id_51_SUBMIT"], ["1"])
        self.assertEqual(body["jakarta.faces.ViewState"], ["VS-TERMS"])

    def test_answer_exam_question_posts_value_change(self) -> None:
        seen: list[dict] = []

        def handler(request: httpx.Request) -> httpx.Response:
            from urllib.parse import parse_qs

            seen.append(parse_qs(request.read().decode()))
            return httpx.Response(
                200,
                text=partial_xml(
                    {
                        "qlist_tbl:0:SelAnswerRadiobox": "<div>ok</div>",
                        "jakarta.faces.ViewState": "VS-ANS",
                    }
                ),
            )

        client = make_client(handler)
        vs = mcqtests.answer_exam_question(
            client,
            MCQ_EXAM_HTML,
            radio_name="qlist_tbl:0:SelAnswerRadiobox",
            value="6966",
            view_state="VS-OLD",
        )
        self.assertEqual(vs, "VS-ANS")
        body = seen[0]
        self.assertEqual(body["jakarta.faces.source"], ["qlist_tbl:0:SelAnswerRadiobox"])
        self.assertEqual(body["jakarta.faces.partial.execute"], ["qlist_tbl:0:SelAnswerRadiobox"])
        self.assertEqual(body["jakarta.faces.partial.render"], ["qlist_tbl:0:SelAnswerRadiobox"])
        self.assertEqual(body["jakarta.faces.behavior.event"], ["valueChange"])
        self.assertEqual(body["jakarta.faces.partial.event"], ["change"])
        self.assertEqual(body["qlist_tbl:0:SelAnswerRadiobox"], ["6966"])
        self.assertEqual(body["jakarta.faces.ViewState"], ["VS-OLD"])

    def test_page_exam_threads_viewstate(self) -> None:
        seen: list[dict] = []

        def handler(request: httpx.Request) -> httpx.Response:
            from urllib.parse import parse_qs

            body = parse_qs(request.read().decode())
            seen.append(body)
            return httpx.Response(
                200,
                text=partial_fragment(
                    "qlisttbl",
                    '<tr data-ri="1"><td>Q2?</td></tr>',
                    view_state="VS-NEW",
                ),
            )

        client = make_client(handler)
        fragment, vs = mcqtests.page_exam(
            client, MCQ_EXAM_HTML, first=1, view_state="VS-1"
        )
        self.assertEqual(seen[0]["jakarta.faces.ViewState"], ["VS-1"])
        self.assertEqual(vs, "VS-NEW")
        self.assertIn("Q2?", fragment)

    def test_submit_end_success_minimal_final_post(self) -> None:
        seen: list[dict] = []

        def handler(request: httpx.Request) -> httpx.Response:
            from urllib.parse import parse_qs

            body = parse_qs(request.read().decode())
            seen.append(body)
            source = body.get("jakarta.faces.source", [""])[0]
            if source == "j_id_1i":
                return httpx.Response(
                    200, text=partial_xml({"submitbtnpanel": "panel"})
                )
            if source == "j_id_3j":
                yes = '<input id="completepf1" type="submit" value="Yes" />'
                return httpx.Response(
                    200,
                    text=partial_xml(
                        {
                            "submitbtnpanel": yes,
                            "j_id__v:jakarta.faces.ViewState:1": "VS-FINAL",
                        }
                    ),
                )
            return httpx.Response(200, text="<div>Scored Exams Report</div>")

        client = make_client(handler)
        result = mcqtests.submit_exam_end(client, MCQ_END_HTML)
        self.assertIn("Scored Exams Report", result)
        final = seen[-1]
        self.assertEqual(final["completepf1"], ["Yes"])
        self.assertEqual(final["confirmstr"], ["SUBMIT"])
        self.assertEqual(final["jakarta.faces.ViewState"], ["VS-FINAL"])
        self.assertNotIn("j_id_3j", final)

    def test_submit_end_too_early_message(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            from urllib.parse import parse_qs

            body = parse_qs(request.read().decode())
            if body.get("jakarta.faces.source") == ["j_id_1i"]:
                return httpx.Response(
                    200, text=partial_xml({"submitbtnpanel": "panel"})
                )
            return httpx.Response(
                200,
                text=partial_xml(
                    {
                        "msg2": "You have not consumed 30-40% of the time "
                        "allocated for the test. Current effective time "
                        "consumed is 20%"
                    }
                ),
            )

        client = make_client(handler)
        with self.assertRaises(mcqtests.McqTestError) as ctx:
            mcqtests.submit_exam_end(client, MCQ_END_HTML)
        self.assertIn("only 20%", str(ctx.exception))

    def test_submit_end_unanswered_message(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            from urllib.parse import parse_qs

            body = parse_qs(request.read().decode())
            source = body.get("jakarta.faces.source", [""])[0]
            if source == "j_id_1i":
                return httpx.Response(200, text=partial_xml({"submitbtnpanel": "panel"}))
            if source == "j_id_3j":
                yes = '<input id="completepf1" type="submit" value="Yes" />'
                return httpx.Response(200, text=partial_xml({"submitbtnpanel": yes}))
            return httpx.Response(
                200,
                text="<div>You have not answered some questions. Click the 'UnAnswered' button...</div>",
            )

        client = make_client(handler)
        with self.assertRaises(mcqtests.McqTestError) as ctx:
            mcqtests.submit_exam_end(client, MCQ_END_HTML)
        self.assertIn("unanswered", str(ctx.exception).lower())


if __name__ == "__main__":
    unittest.main()
