"""Captcha OCR tests (tesseract mocked via the module's _run seam)."""

from __future__ import annotations

import unittest
import unittest.mock
from pathlib import Path

from skillrack_cli.solver import captcha


class ParseExpressionTests(unittest.TestCase):
    def test_operators(self) -> None:
        self.assertEqual(captcha.parse_expression("70+10="), 80)
        self.assertEqual(captcha.parse_expression("x 9 - 4 ="), 5)
        self.assertEqual(captcha.parse_expression("6*7="), 42)
        self.assertEqual(captcha.parse_expression("8x3="), 24)
        self.assertEqual(captcha.parse_expression("20/4="), 5)

    def test_last_match_wins_over_noise_line(self) -> None:
        text = "113224041083@vec\n64+20="
        self.assertEqual(captcha.parse_expression(text), 84)

    def test_no_match(self) -> None:
        self.assertIsNone(captcha.parse_expression("1141="))
        self.assertIsNone(captcha.parse_expression(""))


class SolvePngTests(unittest.TestCase):
    def test_empty_bytes(self) -> None:
        self.assertIsNone(captcha.solve_captcha_png(b""))

    def test_first_pass_success(self) -> None:
        with unittest.mock.patch.object(
            captcha, "_run", return_value="21+1="
        ) as run:
            self.assertEqual(captcha.solve_captcha_png(b"\x89PNG"), 22)
        self.assertEqual(run.call_count, 1)

    def test_upscale_fallback(self) -> None:
        calls: list[list[str]] = []

        def fake_run(cmd: list[str]) -> str:
            calls.append(cmd)
            if cmd[0].endswith(("magick", "convert")):
                Path(cmd[-1]).write_bytes(b"big")
                return ""
            # first tesseract pass misreads '+', upscale pass reads it
            return "1141=" if len(calls) < 3 else "11+1="

        with unittest.mock.patch.object(captcha, "_run", side_effect=fake_run):
            self.assertEqual(captcha.solve_captcha_png(b"\x89PNG"), 12)

    def test_total_failure_returns_none(self) -> None:
        def fake_run(cmd: list[str]) -> str:
            if cmd[0].endswith(("magick", "convert")):
                Path(cmd[-1]).write_bytes(b"big")
            return "garbage"

        with unittest.mock.patch.object(captcha, "_run", side_effect=fake_run):
            self.assertIsNone(captcha.solve_captcha_png(b"\x89PNG"))


if __name__ == "__main__":
    unittest.main()
