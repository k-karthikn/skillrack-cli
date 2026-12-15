"""Offline checks for user_scripts (no network, no site state)."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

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

    def test_free_code_file(self) -> None:
        (self.dir / "10.c").write_text("int main(void){return 0;}\n")
        self.assertEqual(easy.payload_for(10, self.dir),
                         ("int main(void){return 0;}\n", None))

    def test_blanks_preferred_over_code(self) -> None:
        (self.dir / "10.c").write_text("ignored")
        (self.dir / "10.blanks").write_text(json.dumps(["a", "b"]))
        self.assertEqual(easy.payload_for(10, self.dir), (None, ["a", "b"]))

    def test_missing_is_none(self) -> None:
        self.assertIsNone(easy.payload_for(99, self.dir))

    def test_explicit_paths(self) -> None:
        code = self.dir / "x.c"
        code.write_text("code")
        blanks = self.dir / "x.blanks"
        blanks.write_text(json.dumps(["1"]))
        self.assertEqual(easy.read_payload(code), ("code", None))
        self.assertEqual(easy.read_payload(blanks), (None, ["1"]))


class ShowTests(unittest.TestCase):

    def test_ready_column(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "10.c").write_text("x")
            rows = sorted(easy.walk(CATALOGUE["levels"][0]),
                          key=lambda r: r["solved_by"], reverse=True)
            out = io.StringIO()
            with redirect_stdout(out):
                easy.show(rows, Path(tmp))
            text = out.getvalue()
            self.assertIn("10", text)
            self.assertEqual(text.count("yes"), 1)
            self.assertEqual(text.count("no"), 2)


if __name__ == "__main__":
    unittest.main()
