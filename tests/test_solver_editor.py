"""Editor parser tests (free + multifib fixtures)."""

from __future__ import annotations

import unittest

from skillrack import solver
from tests.fixtures_detail import DETAIL_HTML
from tests.fixtures_editor import FREE_EDITOR_HTML, MULTIFIB_EDITOR_HTML


class FreeEditorTests(unittest.TestCase):
    def test_parse_free(self) -> None:
        editor = solver.parse_editor(FREE_EDITOR_HTML)
        self.assertEqual(editor.kind, "free")
        self.assertEqual(editor.code_field, "txtCode")
        self.assertIn("#include <stdio.h>", editor.initial_code)
        self.assertEqual(editor.selected_language, "2")
        self.assertEqual(
            [(option.value, option.label) for option in editor.languages][:2],
            [("2", "C ( gcc 8.x)"), ("9", "CPP23")],
        )
        self.assertEqual(editor.save_button, "j_id_bf")
        self.assertEqual(editor.run_button, "j_id_bg")
        self.assertEqual(editor.run_execute, "txtCode langs customtcpanel j_id_bg")
        self.assertEqual(editor.run_render, "progresspanel srmsg")
        self.assertEqual(editor.view_state, "VS-FREE")
        self.assertEqual(editor.custom_toggle, "customtc")
        self.assertEqual(set(editor.solutions), {"C", "Python3"})
        self.assertIn('printf("x")', editor.solutions["C"])


class MultifibEditorTests(unittest.TestCase):
    def test_parse_multifib(self) -> None:
        editor = solver.parse_editor(MULTIFIB_EDITOR_HTML)
        self.assertEqual(editor.kind, "multifib")
        self.assertEqual(
            editor.blank_fields,
            [f"j_id_8c:{i}:j_id_8e" for i in range(5)],
        )
        self.assertIn("{0}print1ToN({1})", editor.initial_code.replace(" ", ""))
        self.assertIsNone(editor.save_button)
        self.assertEqual(editor.run_button, "j_id_bj")
        self.assertEqual(editor.run_execute, "codeeditorpanel,j_id_bj")
        self.assertEqual(editor.selected_language, "2")

    def test_detail_page_is_not_an_editor(self) -> None:
        with self.assertRaises(solver.SolverError):
            solver.parse_editor(DETAIL_HTML)


if __name__ == "__main__":
    unittest.main()
