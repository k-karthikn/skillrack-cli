"""Medals tests: parsing, fetch (mock transport), CLI parse, formatting."""

from __future__ import annotations

import io
import unittest
import unittest.mock
from contextlib import redirect_stdout
from urllib.parse import parse_qs

import httpx

from skillrack import cli, medals
from skillrack.cli import interactive_lists
from skillrack.medals.parse import FORM_MARKER
from tests.fixtures_medals import MEDALS_PAGE2_FRAGMENT, MEDALS_PAGE_HTML
from tests.support import VS_UPDATE, FakePrompter, make_client, partial_xml


def _post_handler(seen: list):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(200, text=MEDALS_PAGE_HTML)
        seen.append(parse_qs(request.read().decode()))
        return httpx.Response(
            200, text=partial_xml({"rptbl": MEDALS_PAGE2_FRAGMENT, VS_UPDATE: "VS2"})
        )
    return handler


class ParseTests(unittest.TestCase):
    def test_parse_summary(self) -> None:
        result = medals.parse_summary(MEDALS_PAGE_HTML)
        self.assertEqual(
            result.own,
            medals.MedalCounts(gold=1, silver=2, bronze=95),
        )
        self.assertEqual([b.branch for b in result.branches], ["CSE", "IT"])
        self.assertEqual([b.counts.bronze for b in result.branches], [100, 5])
        self.assertEqual([t.team for t in result.teams], ["CSE B"])
        self.assertEqual(result.teams[0].staff, ["A", "B"])

    def test_parse_student_rows_from_page(self) -> None:
        rows = medals.parse_student_rows(MEDALS_PAGE_HTML)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0].name, "NAME ONE")
        self.assertEqual(rows[0].branch, "IT")
        self.assertEqual(rows[0].registration, "111")
        self.assertEqual(rows[0].school, 44)
        self.assertEqual(rows[0].counts.bronze, 1375)

    def test_find_filter_field(self) -> None:
        self.assertEqual(medals.find_filter_field(MEDALS_PAGE_HTML),
                         "rptbl:j_id_44:filter")

    def test_row_count_and_page_size(self) -> None:
        self.assertEqual(medals.row_count_of(MEDALS_PAGE_HTML), 962)
        self.assertEqual(medals.rows_per_page_of(MEDALS_PAGE_HTML), 50)


class FetchTests(unittest.TestCase):
    def test_summary_mode_no_posts(self) -> None:
        client = make_client(lambda request: httpx.Response(200, text=MEDALS_PAGE_HTML))
        result = medals.fetch_medals(client)
        self.assertEqual(len(result.branches), 2)
        self.assertEqual(result.students, [])

    def test_students_all_posts_page_payload(self) -> None:
        seen: list = []
        client = make_client(_post_handler(seen))
        result = medals.fetch_medals(client, students=True)
        self.assertEqual(len(result.students), 1)
        self.assertEqual(result.students[0].registration, "333")
        self.assertEqual(seen[0]["rptbl_first"], ["0"])
        self.assertEqual(seen[0]["rptbl_rows"], ["50"])
        self.assertEqual(seen[0][FORM_MARKER], ["1"])

    def test_filter_mode_posts_filtering(self) -> None:
        seen: list = []
        client = make_client(_post_handler(seen))

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=MEDALS_PAGE_HTML)
            seen.append(parse_qs(request.read().decode()))
            return httpx.Response(
                200, text=partial_xml({"rptbl": MEDALS_PAGE2_FRAGMENT, VS_UPDATE: "VS2"})
            )

        result = medals.fetch_medals(client, filter_text="NAME")
        self.assertEqual(result.filter_text, "NAME")
        self.assertEqual(len(result.students), 1)
        self.assertEqual(seen[0]["rptbl_filtering"], ["true"])
        self.assertEqual(seen[0]["rptbl:j_id_44:filter"], ["NAME"])

    def test_page_slice_uses_rows_from_site(self) -> None:
        seen: list = []
        client = make_client(_post_handler(seen))
        result = medals.fetch_medals(client, students=True, page=0, rows=50)
        self.assertEqual(len(result.students), 1)
        self.assertEqual(seen[0]["rptbl_first"], ["0"])

    def test_rows_must_match_site_page_size(self) -> None:
        client = make_client(lambda request: httpx.Response(200, text=MEDALS_PAGE_HTML))
        with self.assertRaises(medals.MedalsError):
            medals.fetch_medals(client, students=True, rows=5)

    def test_all_pages_thread_latest_view_state(self) -> None:
        row = (
            '<tr data-ri="{i}"><td>N{i}\nIT\n{r}</td><td>'
            '<table class="ui-noborder"><tbody><tr>'
            '<td>0/10</td><td>1</td><td>0</td><td>0</td><td>1</td>'
            "</tr></tbody></table></td></tr>"
        )
        page = MEDALS_PAGE_HTML.replace(
            "rows:50,rowCount:962", "rows:50,rowCount:51"
        )
        first_page = "".join(row.format(i=i, r=1000 + i) for i in range(50))
        second_page = row.format(i=50, r=1050)
        seen: list[dict] = []

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=page)
            body = parse_qs(request.read().decode())
            seen.append(body)
            if len(seen) == 1:
                return httpx.Response(
                    200,
                    text=partial_xml(
                        {"rptbl": first_page, VS_UPDATE: "VS2"}
                    ),
                )
            return httpx.Response(
                200, text=partial_xml({"rptbl": second_page, VS_UPDATE: "VS3"})
            )

        result = medals.fetch_medals(make_client(handler), students=True)
        self.assertEqual(len(seen), 2)
        self.assertEqual(
            seen[0]["jakarta.faces.ViewState"], ["VS-MEDALS"]
        )
        self.assertEqual(seen[1]["jakarta.faces.ViewState"], ["VS2"])
        self.assertEqual(seen[1]["rptbl_first"], ["50"])
        self.assertEqual(len(result.students), 51)


class FormatTests(unittest.TestCase):
    def test_format_student_marks_own(self) -> None:
        row = medals.StudentMedal(
            rank=1, name="NAME ONE", branch="IT", registration="111",
            level="0/10", school=44,
            counts=medals.MedalCounts(gold=0, silver=0, bronze=1375),
        )
        text = medals.format_student(row, own_roll="111")
        self.assertIn("<- you", text)
        self.assertNotIn("<- you", medals.format_student(row))

    def test_cli_parser(self) -> None:
        args = cli.build_parser().parse_args(
            ["medals", "--students", "--page", "1", "--rows", "50"]
        )
        self.assertEqual(args.func, cli.cmd_medals)
        self.assertTrue(args.students)
        self.assertEqual(args.page, 1)
        self.assertEqual(args.rows, 50)


class TeamMedalsMenuTests(unittest.TestCase):
    def test_medals_menu_summary_prints(self) -> None:
        prompter = FakePrompter(["Summary"])
        out = io.StringIO()
        result = medals.parse_summary(MEDALS_PAGE_HTML)

        def fake_guarded(action, errors):
            return result, 0

        with unittest.mock.patch.object(
            interactive_lists, "guarded", fake_guarded
        ), redirect_stdout(out):
            printed = interactive_lists._medals_menu(object(), prompter)
        self.assertTrue(printed)
        self.assertIn("Branch Medal Ranking", out.getvalue())


if __name__ == "__main__":
    unittest.main()
