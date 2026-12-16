"""Offline parser tests for read-only problem browsing."""

from __future__ import annotations

import unittest

from skillrack import problems
from tests.fixtures_detail import DETAIL_HTML, LIST_HTML, PNG_BYTES
from tests.fixtures_pages import (
    CATEGORIES_HTML,
    LEVELS_HTML,
    SETS_HTML,
    TRACKS_HTML,
)


class ParserTests(unittest.TestCase):
    def test_levels_skip_non_level_cards(self) -> None:
        levels = problems.parse_levels(LEVELS_HTML)
        self.assertEqual(
            [(lv.label, lv.lev) for lv in levels],
            [("Level 1", 1), ("Level 2", 2)],  # Prime (100) deliberately excluded
        )

    def test_categories_label_split_from_title(self) -> None:
        categories = problems.parse_categories(CATEGORIES_HTML)
        self.assertEqual(categories[0].title, "KICKSTART for ABSOLUTE Beginner")
        self.assertEqual(categories[0].label, "Standard")
        self.assertEqual(categories[0].button_id, "pkglistform:cttbl:0:j_id_41")
        self.assertEqual(categories[1].title, "Strings")

    def test_tracks_sets_problems(self) -> None:
        tracks = problems.parse_tracks(TRACKS_HTML)
        self.assertEqual(
            [t.title for t in tracks], ["KICKSTART (Code Solution)", "Recursion"]
        )

        sets = problems.parse_sets(SETS_HTML)
        self.assertEqual(sets[0].title, "KICKSTART PLUS RECURSION - 001")
        self.assertEqual(sets[0].language, "C")
        self.assertEqual(sets[0].challenges_count, 5)

        items = problems.parse_problems(LIST_HTML)
        self.assertEqual(items[0].program_id, 9862)
        self.assertEqual(items[0].title, "Recursive Function - print1ToN")
        self.assertEqual(items[0].solved_by, 5560)

    def test_detail_extracts_statement_and_captcha(self) -> None:
        detail = problems.parse_problem_detail(DETAIL_HTML)
        self.assertEqual(detail.program_id, 9866)
        self.assertEqual(detail.title, "Recursive Function - getFactorial")
        self.assertEqual(detail.set_title, "KICKSTART PLUS RECURSION - 001")
        self.assertEqual(detail.time_limit_ms, 500)
        self.assertIn("getFactorial", detail.statement)
        self.assertIn("1 <= N <= 15", detail.statement)
        self.assertTrue(detail.captcha_present)
        self.assertEqual(detail.captcha_png, PNG_BYTES)

    def test_detail_rejects_invalid_captcha_base64(self) -> None:
        html = (
            '<img id="j_id_75" '
            'src="data:image/png;base64,!!!!">'
        )
        detail = problems.parse_problem_detail(html)
        self.assertTrue(detail.captcha_present)
        self.assertIsNone(detail.captcha_png)


if __name__ == "__main__":
    unittest.main()
