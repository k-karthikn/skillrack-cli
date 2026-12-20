"""Stats/reports tests: parsers + read-only post shapes (mocked)."""

from __future__ import annotations

import unittest
import unittest.mock
from urllib.parse import parse_qs

import httpx

from skillrack import cli, stats
from skillrack.cli import stats_cmds
from skillrack.stats import code as stats_code
from skillrack.stats import code_parse as stats_code_parse
from skillrack.stats import score as stats_score
from tests.fixtures_stats import (
    CODE_FORM_HTML,
    CODE_PAGE_HTML,
    CODE_SUMMARY_COMMA_HTML,
    CODE_SUMMARY_HTML,
    MCQ_DETAIL_HTML,
    MCQ_LIST_HTML,
    SCORE_HTML,
    TIME_HTML,
)
from tests.support import make_client, partial_fragment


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

    def test_detail_out_of_range_raises(self) -> None:
        client = make_client(
            lambda request: httpx.Response(200, text=MCQ_LIST_HTML)
        )
        for index in (-1, 2):
            with self.assertRaises(stats.StatsError) as ctx:
                stats.fetch_mcq_detail(client, index)
            self.assertIn("out of range", str(ctx.exception))


class CodeTests(unittest.TestCase):
    def test_page_parse_and_summary_post(self) -> None:
        rows = stats.parse_code_rows(CODE_PAGE_HTML)
        self.assertEqual(rows[0].schedule_id, "123")
        self.assertEqual(rows[0].test_id, "456")

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=CODE_PAGE_HTML)
            body = parse_qs(request.read().decode())
            self.assertIn("tbl:0:j_id_3y", body)
            return httpx.Response(200, text=CODE_PAGE_HTML + CODE_SUMMARY_HTML)

        summary = stats.fetch_code_summary(make_client(handler), 0)
        self.assertEqual(
            (summary.total, summary.solved, summary.points, summary.resume_count),
            (5, 5, "50", 1),
        )
        self.assertIn("Solved: 5", stats_cmds.format_code_summary(summary))

    def test_comma_challenge_total_parses(self) -> None:
        summary = stats_code_parse.parse_code_summary(CODE_SUMMARY_COMMA_HTML)
        self.assertEqual((summary.challenges, summary.total), ("2,4", 6))
        self.assertEqual(
            stats_cmds.format_code_summary(summary),
            "Total Challenges: 6  Solved: 1  Points: 18  Resume Count: 1",
        )

    def test_summary_row_one_uses_global_button(self) -> None:
        seen: list[dict] = []

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=CODE_PAGE_HTML)
            body = parse_qs(request.read().decode())
            if "tbl_pagination" in body:
                fragment = (
                    "<div>FAKE CODE TEST TWO (ScheduleId- 789)(Id- 101)</div>"
                    "<div>2-Jan-2026 08:00</div><div>to</div>"
                    "<div>2-Jan-2026 16:00</div>"
                    '<button id="tbl:1:j_id_3y" name="tbl:1:j_id_3y" '
                    'type="submit">View</button>'
                )
                return httpx.Response(200, text=partial_fragment("tbl", fragment))
            seen.append(body)
            return httpx.Response(200, text=CODE_FORM_HTML + CODE_SUMMARY_COMMA_HTML)

        summary = stats.fetch_code_summary(make_client(handler), 1)
        self.assertIn("tbl:1:j_id_3y", seen[0])
        self.assertEqual(summary.total, 6)

    def test_summary_out_of_range_raises(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=CODE_PAGE_HTML)
            return httpx.Response(200, text=partial_fragment("tbl", ""))

        with self.assertRaises(stats.StatsError) as ctx:
            stats.fetch_code_summary(make_client(handler), 1)
        self.assertIn("out of range", str(ctx.exception))

    def test_code_report_with_summaries(self) -> None:
        page_two = (
            "<div>FAKE CODE TEST TWO (ScheduleId- 789)(Id- 101)</div>"
            "<div>2-Jan-2026 08:00</div><div>to</div><div>2-Jan-2026 16:00</div>"
            '<button id="tbl:1:j_id_3y" name="tbl:1:j_id_3y" '
            'type="submit">View</button>'
        )

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=CODE_PAGE_HTML)
            body = parse_qs(request.read().decode())
            if "tbl_pagination" in body:
                fragment = page_two if body["tbl_first"] == ["1"] else ""
                return httpx.Response(200, text=partial_fragment("tbl", fragment))
            if "tbl:0:j_id_3y" in body:
                return httpx.Response(200, text=CODE_PAGE_HTML + CODE_SUMMARY_HTML)
            self.assertIn("tbl:1:j_id_3y", body)
            return httpx.Response(200, text=CODE_FORM_HTML + CODE_SUMMARY_COMMA_HTML)

        rows = stats.fetch_code_reports(make_client(handler), with_summaries=True)
        self.assertEqual([row.index for row in rows], [0, 1])
        self.assertEqual(rows[0].summary.total, 5)
        self.assertEqual(rows[1].summary.points, "18")

    def test_code_report_repeated_page_stops(self) -> None:
        posts = 0

        def handler(request: httpx.Request) -> httpx.Response:
            nonlocal posts
            if request.method == "GET":
                return httpx.Response(200, text=CODE_PAGE_HTML)
            posts += 1
            return httpx.Response(
                200, text=partial_fragment("tbl", CODE_PAGE_HTML)
            )

        rows = stats.fetch_code_reports(make_client(handler))
        self.assertEqual([(r.schedule_id, r.test_id) for r in rows], [("123", "456")])
        self.assertEqual(posts, 1)

    def test_code_report_page_cap_stops(self) -> None:
        posts = 0

        def handler(request: httpx.Request) -> httpx.Response:
            nonlocal posts
            if request.method == "GET":
                return httpx.Response(200, text=CODE_PAGE_HTML)
            posts += 1
            fragment = (
                f"<div>ROW {posts} (ScheduleId- {posts})(Id- {posts})</div>"
            )
            return httpx.Response(200, text=partial_fragment("tbl", fragment))

        with unittest.mock.patch.object(stats_code, "MAX_CODE_REPORT_PAGES", 2):
            rows = stats.fetch_code_reports(make_client(handler))
        self.assertEqual(len(rows), 3)
        self.assertEqual(posts, 2)

    def test_code_report_malformed_partial_raises(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=CODE_PAGE_HTML)
            return httpx.Response(200, text="<partial-response><broken")

        with self.assertRaises(stats.StatsError) as ctx:
            stats.fetch_code_reports(make_client(handler))
        self.assertIn("malformed partial response", str(ctx.exception))


    def test_code_page_missing_viewstate_raises_stats_error(self) -> None:
        html = CODE_PAGE_HTML.replace("jakarta.faces.ViewState", "other")
        client = make_client(lambda r: httpx.Response(200, text=html))
        with self.assertRaises(stats.StatsError) as ctx:
            stats.fetch_code_reports(client)
        self.assertIn("ViewState", str(ctx.exception))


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

    def test_empty_target_table_does_not_fall_back(self) -> None:
        html = (
            '<table><tbody id="report:timeconsumingqnstbl_data"></tbody></table>'
            '<table><tbody id="report:othertbl_data">'
            "<tr><td>Other</td><td>1 sec</td><td>T</td><td>S</td></tr>"
            "</tbody></table>"
        )
        self.assertEqual(stats_score.parse_time_rows(html), [])


class StatsCliTests(unittest.TestCase):
    def test_parser(self) -> None:
        args = cli.build_parser().parse_args(["stats", "mcq", "--view", "2"])
        self.assertEqual(args.func, cli.cmd_stats_mcq)
        self.assertEqual(args.view, 2)


if __name__ == "__main__":
    unittest.main()
