"""Level 1 (tutorials) browsing tests (mocked transport)."""

from __future__ import annotations

import unittest
from urllib.parse import parse_qs

import httpx

from skillrack_cli import problems, solver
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


if __name__ == "__main__":
    unittest.main()
