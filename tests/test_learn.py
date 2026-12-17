"""Level 1 (tutorials) browsing tests (mocked transport)."""

from __future__ import annotations

import unittest
from urllib.parse import parse_qs

import httpx

from skillrack import cli, problems, solver
from tests.fixtures_editor import FREE_EDITOR_HTML
from tests.fixtures_pages import CATEGORIES_HTML, TRACKS_HTML
from tests.fixtures_tutor import COURSE_HTML, LESSON_GATE_HTML, SUMMARY_HTML
from tests.support import make_client


def _handler(request: httpx.Request) -> httpx.Response:
    if request.method == "GET":
        return httpx.Response(200, text=CATEGORIES_HTML)
    keys = set(parse_qs(request.read().decode()))
    if "j_id_4i:cttbl:0:j_id_4q" in keys:
        return httpx.Response(200, text=LESSON_GATE_HTML)
    if "pkglistform:cttbl:0:j_id_41" in keys:
        return httpx.Response(200, text=TRACKS_HTML)
    if "pkglistform:j_id_49:0:j_id_4h" in keys:
        return httpx.Response(200, text=COURSE_HTML)
    return httpx.Response(500, text="unexpected")


class ChapterParseTests(unittest.TestCase):
    def test_parse_chapters_both_tabs(self) -> None:
        chapters = problems.parse_chapters(COURSE_HTML)
        self.assertEqual(len(chapters), 2)
        self.assertEqual(chapters[0].title, "J-H001 Primitive Data Types")
        self.assertEqual(chapters[0].status, "learning")
        self.assertEqual(chapters[0].units, 3)
        self.assertEqual(chapters[1].status, "completed")
        self.assertEqual(chapters[1].button_id, "j_id_4i:completedtbl:0:j_id_4z")


class Level1ApiTests(unittest.TestCase):
    def test_categories_and_sets(self) -> None:
        client = make_client(_handler)
        categories = problems.list_categories(client, 1)
        self.assertEqual(categories[0].title, "KICKSTART for ABSOLUTE Beginner")
        sets = problems.list_sets(client, 1, 0, 0)
        self.assertEqual([s.title for s in sets],
                         ["J-H001 Primitive Data Types", "J-H000 Intro"])
        self.assertEqual(sets[0].challenges_count, 3)

    def test_list_and_show_lesson_gate(self) -> None:
        client = make_client(_handler)
        items = problems.list_problems(client, 1, 0, 0, 0)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].program_id, 1626)
        detail = problems.get_problem_detail(
            client, 1, 0, 0, 0, problem_index=0
        )
        self.assertEqual(detail.program_id, 1626)
        self.assertEqual(detail.title, "Primitive Data Types - char")
        self.assertTrue(detail.captcha_present)
        self.assertIn("public class Hello", detail.statement)

    def test_summary_detail(self) -> None:
        chapter = problems.parse_chapters(COURSE_HTML)[1]
        detail = problems.lesson_detail(SUMMARY_HTML, chapter)
        self.assertEqual(detail.title, "Printing output")
        self.assertFalse(detail.captcha_present)
        self.assertIn("Hint:", detail.statement)
        self.assertNotIn("Ambiance", detail.statement)
        self.assertNotIn("ONLY VIEW MODE", detail.statement)


class TutorEntryTests(unittest.TestCase):
    def test_open_editor_via_lesson_gate(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=CATEGORIES_HTML)
            keys = set(parse_qs(request.read().decode()))
            if "capval" in keys:
                return httpx.Response(200, text=FREE_EDITOR_HTML)
            if "j_id_4i:cttbl:0:j_id_4q" in keys:
                return httpx.Response(200, text=LESSON_GATE_HTML)
            if "pkglistform:cttbl:0:j_id_41" in keys:
                return httpx.Response(200, text=TRACKS_HTML)
            if "pkglistform:j_id_49:0:j_id_4h" in keys:
                return httpx.Response(200, text=COURSE_HTML)
            return httpx.Response(500, text="unexpected")

        editor = solver.open_editor(
            make_client(handler), 1, 0, 0, 0,
            program_id=1626, captcha_answer=48,
        )
        self.assertEqual(editor.kind, "free")
        self.assertIsNotNone(editor.run_button)
        # Tutor editors skip the snapshot poll (it view-expires there).
        self.assertIsNone(editor.snapshot_poll)


class HarvestTests(unittest.TestCase):
    def test_harvest_completed_units(self) -> None:
        from skillrack.problems.learn_harvest import harvest_completed

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=CATEGORIES_HTML)
            body = parse_qs(request.read().decode())
            keys = set(body)
            if "j_id_3o_input" in keys:
                fragment = (
                    "<div>Variables</div>"
                    '<textarea id="txtCode" name="txtCode">int y = 2;</textarea>'
                )
                return httpx.Response(
                    200,
                    text=(
                        '<?xml version="1.0"?><partial-response><changes>'
                        f'<update id="code"><![CDATA[{fragment}]]></update>'
                        '<update id="j_id__v_0:jakarta.faces.ViewState:1">'
                        "<![CDATA[VS2]]></update></changes></partial-response>"
                    ),
                )
            if "j_id_4i:completedtbl:0:j_id_4z" in keys:
                return httpx.Response(200, text=SUMMARY_HTML)
            if "pkglistform:cttbl:0:j_id_41" in keys:
                return httpx.Response(200, text=TRACKS_HTML)
            if "pkglistform:j_id_49:0:j_id_4h" in keys:
                return httpx.Response(200, text=COURSE_HTML)
            return httpx.Response(500, text="unexpected")

        _chapter, units = harvest_completed(make_client(handler), 0, 0, 1)
        self.assertEqual([u.label for u in units], ["Printing output", "Variables"])
        self.assertIn("int y = 2;", units[1].code)

    def test_harvest_threads_viewstate_and_current_code(self) -> None:
        from skillrack.problems.learn_harvest import harvest_completed

        summary = SUMMARY_HTML.replace(
            '<option value="u2">Variables</option>',
            '<option value="u2">Variables</option>\n'
            '<option value="u3">Loops</option>',
        )
        labels = {"u2": "Variables", "u3": "Loops"}
        codes = {"u2": "int y = 2;", "u3": "int z = 3;"}
        seen: list[dict] = []

        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "GET":
                return httpx.Response(200, text=CATEGORIES_HTML)
            body = parse_qs(request.read().decode())
            keys = set(body)
            if "j_id_3o_input" in keys:
                seen.append(body)
                unit = body["j_id_3o_input"][0]
                fragment = (
                    f"<div>{labels[unit]}</div>"
                    f'<textarea id="txtCode" name="txtCode">{codes[unit]}</textarea>'
                )
                vs = "VS2" if unit == "u2" else "VS3"
                return httpx.Response(
                    200,
                    text=(
                        '<?xml version="1.0"?><partial-response><changes>'
                        f'<update id="code"><![CDATA[{fragment}]]></update>'
                        '<update id="j_id__v_0:jakarta.faces.ViewState:1">'
                        f"<![CDATA[{vs}]]></update></changes></partial-response>"
                    ),
                )
            if "j_id_4i:completedtbl:0:j_id_4z" in keys:
                return httpx.Response(200, text=summary)
            if "pkglistform:cttbl:0:j_id_41" in keys:
                return httpx.Response(200, text=TRACKS_HTML)
            if "pkglistform:j_id_49:0:j_id_4h" in keys:
                return httpx.Response(200, text=COURSE_HTML)
            return httpx.Response(500, text="unexpected")

        _chapter, units = harvest_completed(make_client(handler), 0, 0, 1)
        self.assertEqual(
            [u.code for u in units],
            ['System.out.println("hi");', "int y = 2;", "int z = 3;"],
        )
        self.assertEqual(len(seen), 2)
        self.assertEqual(seen[0]["txtCode"], ['System.out.println("hi");'])
        self.assertEqual(seen[0]["jakarta.faces.ViewState"], ["VS-SUM"])
        self.assertEqual(seen[1]["txtCode"], ["int y = 2;"])
        self.assertEqual(seen[1]["jakarta.faces.ViewState"], ["VS2"])


class UnitsCliTests(unittest.TestCase):
    def test_parser(self) -> None:
        args = cli.build_parser().parse_args(
            ["problems", "units", "--category", "0", "--track", "0", "--set", "1"]
        )
        self.assertEqual(args.func, cli.cmd_problems_units)
        args2 = cli.build_parser().parse_args(
            ["problems", "editor", "--level", "2", "--category", "0",
             "--track", "0", "--set", "0", "--program-id", "7870"]
        )
        self.assertEqual(args2.func, cli.cmd_problems_editor)


if __name__ == "__main__":
    unittest.main()
