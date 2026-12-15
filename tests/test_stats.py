"""Stats/reports tests: parsers + read-only post shapes (mocked)."""

from __future__ import annotations

import unittest
from urllib.parse import parse_qs

import httpx

from skillrack_cli import cli, stats
from skillrack_cli.stats import score as stats_score
from tests.fixtures_stats import (
    CODE_PAGE_HTML,
    MCQ_DETAIL_HTML,
    MCQ_LIST_HTML,
    SCORE_HTML,
    TIME_HTML,
)
from tests.support import make_client

VS_UPDATE = "j_id__v_0:jakarta.faces.ViewState:1"


def _partial(fragment: str) -> str:
    return (
        '<?xml version="1.0"?><partial-response><changes>'
        f'<update id="tbl"><![CDATA[{fragment}]]></update>'
        f'<update id="{VS_UPDATE}"><![CDATA[VS2]]></update>'
        "</changes></partial-response>"
    )


class McqTests(unittest.TestCase):
    def test_list_parse(self) -> None:
        rows = stats.parse_mcq_list(MCQ_LIST_HTML)
        self.assertEqual(rows[0].name, "FAKE TEST ONE")
        self.assertEqual(rows[0].refid, "111")
        self.assertEqual(rows[1].score, "96 %")

    def test_detail_parse_and_post(self) -> None:
        seen: list[dict] = []

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=MCQ_LIST_HTML)
            seen.append(parse_qs(request.read().decode()))
            return httpx.Response(200, text=MCQ_DETAIL_HTML)

        detail = stats.fetch_mcq_detail(make_client(handler), 0)
        self.assertEqual(detail.questions[0].refid, "999")
        self.assertEqual(seen[0]["exam:tbl:0:j_id_40"], ["exam:tbl:0:j_id_40"])


class CodeTests(unittest.TestCase):
    def test_page_parse_and_summary_post(self) -> None:
        rows = stats.parse_code_rows(CODE_PAGE_HTML)
        self.assertEqual(rows[0].schedule_id, "123")
        self.assertEqual(rows[0].test_id, "456")

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=CODE_PAGE_HTML)
            return httpx.Response(
                200,
                text=(
                    CODE_PAGE_HTML
                    + "<div>FAKE CODE TEST Total Challenges: 5 Solved: 5 "
                    "Points: 50 Resume Count: 1</div>"
                ),
            )

        summary = stats.fetch_code_summary(make_client(handler), 0)
        self.assertIn("Solved: 5", summary)


class ScoreTimeTests(unittest.TestCase):
    def test_score_parse(self) -> None:
        result = stats_score.parse_score_analysis(SCORE_HTML)
        self.assertEqual(result.previous_at, "01-Jan-2026 10:00")
        self.assertEqual((result.topics[0].correct, result.topics[0].wrong), (10, 2))
        self.assertEqual(result.subtopics[0].verdict, "STRONG")

    def test_time_parse_and_defaults(self) -> None:
        rows = stats_score.parse_time_rows(TIME_HTML)
        self.assertEqual(rows[0].time_spent, "9 mins 44 secs")
        self.assertEqual(rows[0].topic, "Topic A")

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=TIME_HTML)
            body = parse_qs(request.read().decode())
            self.assertEqual(body["report:j_id_3p_input"], ["1"])
            return httpx.Response(200, text=TIME_HTML)

        fetched = stats_score.fetch_time_questions(make_client(handler))
        self.assertEqual(len(fetched), 1)


class StatsCliTests(unittest.TestCase):
    def test_parser(self) -> None:
        args = cli.build_parser().parse_args(["stats", "mcq", "--view", "2"])
        self.assertEqual(args.func, cli.cmd_stats_mcq)
        self.assertEqual(args.view, 2)


if __name__ == "__main__":
    unittest.main()
