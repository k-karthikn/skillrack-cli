"""Offline checks for user_scripts (no network, no site state)."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "user_scripts"))

import easy_catalogue as easy  # noqa: E402

CATALOGUE = {
    "levels": [
        {
            "level": 2,
            "categories": [
                {
                    "tracks": [
                        {
                            "sets": [
                                {
                                    "problems": [
                                        {"program_id": 30, "title": "B", "solved_by": 9},
                                        {"program_id": 10, "title": "A", "solved_by": 99},
                                        {"program_id": None, "title": "skip me"},
                                    ]
                                },
                                {"problems": [{"program_id": 20, "title": "C",
                                               "solved_by": None}]},
                            ]
                        }
                    ]
                }
            ],
        }
    ]
}


class WalkTests(unittest.TestCase):

    def test_coordinates_and_skips(self) -> None:
        rows = list(easy.walk(CATALOGUE["levels"][0]))
        self.assertEqual([r["program_id"] for r in rows], [30, 10, 20])
        self.assertEqual((rows[0]["category"], rows[0]["track"],
                          rows[0]["set_index"]), (0, 0, 0))
        self.assertEqual(rows[2]["set_index"], 1)
        self.assertEqual(rows[2]["solved_by"], 0)  # None -> 0 for sorting

    def test_rank_is_most_solved_first(self) -> None:
        rows = sorted(easy.walk(CATALOGUE["levels"][0]),
                      key=lambda r: r["solved_by"], reverse=True)
        self.assertEqual([r["program_id"] for r in rows], [10, 30, 20])


class PayloadTests(unittest.TestCase):

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_python_payload(self) -> None:
        (self.dir / "10.py").write_text("print(1)\n")
        path = easy.payload_path(10, self.dir)
        self.assertEqual(path.name, "10.py")
        self.assertEqual(easy.payload_of(path), ("print(1)\n", None))

    def test_blanks_win_over_source(self) -> None:
        (self.dir / "10.py").write_text("ignored")
        (self.dir / "10.blanks").write_text(json.dumps(["a", "b"]))
        path = easy.payload_path(10, self.dir)
        self.assertEqual(path.suffix, ".blanks")
        self.assertEqual(easy.payload_of(path), (None, ["a", "b"]))

    def test_suffix_order(self) -> None:
        for suffix in (".java", ".cpp", ".c", ".py"):
            (self.dir / f"10{suffix}").write_text("x")
        self.assertEqual(easy.payload_path(10, self.dir).suffix, ".py")

    def test_missing_is_none(self) -> None:
        self.assertIsNone(easy.payload_path(99, self.dir))


class LanguageTests(unittest.TestCase):

    editor = SimpleNamespace(
        selected_language="c",
        languages=[
            SimpleNamespace(value="c", label="C ( gcc 8.x)"),
            SimpleNamespace(value="cpp23", label="CPP23 (23)"),
            SimpleNamespace(value="py3", label="Python3 (3.12)"),
            SimpleNamespace(value="java", label="Java ( 21.0)"),
        ],
    )

    def value(self, suffix: str):
        return easy.resolve_language(self.editor, Path(f"10{suffix}"))

    def test_python(self) -> None:
        self.assertEqual(self.value(".py"), "py3")

    def test_c_does_not_match_cpp(self) -> None:
        self.assertEqual(self.value(".c"), "c")

    def test_cpp(self) -> None:
        self.assertEqual(self.value(".cpp"), "cpp23")

    def test_java(self) -> None:
        self.assertEqual(self.value(".java"), "java")

    def test_blanks_has_no_language(self) -> None:
        self.assertIsNone(self.value(".blanks"))


class ShowTests(unittest.TestCase):

    def test_payload_column(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "10.py").write_text("x")
            rows = sorted(easy.walk(CATALOGUE["levels"][0]),
                          key=lambda r: r["solved_by"], reverse=True)
            out = io.StringIO()
            with redirect_stdout(out):
                easy.show(rows, Path(tmp))
            text = out.getvalue()
            self.assertIn("10", text)
            self.assertEqual(text.count(" py "), 1)
            self.assertEqual(text.count(" none "), 2)


if __name__ == "__main__":
    unittest.main()
