"""Captcha prompt, optional-dependency degradation, and facade tests."""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
import unittest.mock
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from skillrack_cli import Skillrack, solver
from skillrack_cli.cli.captcha_prompt import prompt_for_captcha
from skillrack_cli.solver import captcha_entry, captcha_store
from skillrack_cli import cli, problems, session
from tests.fixtures_detail import DETAIL_HTML, PNG_BYTES
from tests.support import make_client


class PromptTests(unittest.TestCase):
    def _challenge(self) -> captcha_store.CaptchaChallenge:
        return captcha_store.CaptchaChallenge(
            png=PNG_BYTES,
            image_path=Path("/tmp/cap.png"),
            directory=Path("/tmp"),
            program_id=9862,
        )

    def test_invalid_then_valid_answer_retries(self) -> None:
        class Prompter:
            def __init__(self):
                self.answers = iter(["oops", "48"])

            def text(self, message):
                return next(self.answers)

        err = io.StringIO()
        with redirect_stderr(err):
            ans = prompt_for_captcha(self._challenge(), prompter=Prompter())
        self.assertEqual(ans, 48)
        self.assertIn("/tmp/cap.png", err.getvalue())
        self.assertIn("/tmp", err.getvalue())

    def test_blank_skips(self) -> None:
        class Prompter:
            def text(self, message):
                return "   "

        err = io.StringIO()
        with redirect_stderr(err):
            self.assertIsNone(prompt_for_captcha(self._challenge(), prompter=Prompter()))

    def test_non_tty_skips_with_path_message(self) -> None:
        err = io.StringIO()
        with unittest.mock.patch.object(sys.stdin, "isatty", return_value=False), \
             redirect_stderr(err):
            self.assertIsNone(prompt_for_captcha(self._challenge()))
        self.assertIn("/tmp/cap.png", err.getvalue())


class OptionalDependencyTests(unittest.TestCase):
    def test_missing_tesseract_degrades_to_none(self) -> None:
        from skillrack_cli.solver import captcha

        with unittest.mock.patch.object(captcha.shutil, "which", return_value=None):
            self.assertIsNone(captcha.solve_captcha_png(PNG_BYTES))

    def test_missing_pillow_degrades_to_none(self) -> None:
        from skillrack_cli.solver import captcha

        with unittest.mock.patch.dict(
            sys.modules, {"skillrack_cli.solver.captcha_preprocess": None}
        ), unittest.mock.patch.object(
            captcha.shutil, "which", return_value="/usr/bin/tesseract"
        ):
            self.assertEqual(captcha._candidate_answers(PNG_BYTES), [])
            self.assertIsNone(captcha.solve_captcha_png(PNG_BYTES))


class FacadeFallbackTests(unittest.TestCase):
    def test_facade_callback_and_challenge_path(self) -> None:
        from tests.test_facade import _handler

        with tempfile.TemporaryDirectory() as tmp:
            site = Skillrack(make_client(_handler))
            saved = Path(tmp) / "f.png"
            seen = []

            def prompt(challenge):
                seen.append(challenge)
                return 48

            with unittest.mock.patch.object(
                captcha_entry, "solve_captcha_png", return_value=None
            ):
                editor = site.open_problem(
                    2, 0, 0, 0, program_id=9862,
                    captcha_prompt=prompt, captcha_out=saved,
                )
            self.assertEqual(editor.kind, "multifib")
            self.assertTrue(saved.exists())
            self.assertEqual(seen[0].image_path, saved)
            with unittest.mock.patch.object(
                captcha_entry, "solve_captcha_png", return_value=None
            ):
                with self.assertRaises(solver.CaptchaRequired) as ctx:
                    site.open_problem(
                        2, 0, 0, 0, program_id=9862, captcha_dir=Path(tmp) / "d",
                    )
            self.assertTrue(ctx.exception.image_path.exists())
            self.assertEqual(
                ctx.exception.directory, Path(tmp) / "d"
            )


class ShowCaptchaDirTests(unittest.TestCase):
    def test_problems_show_saves_into_captcha_dir(self) -> None:
        detail = problems.parse_problem_detail(DETAIL_HTML)
        with tempfile.TemporaryDirectory() as tmp:
            out, err = io.StringIO(), io.StringIO()
            args = cli.build_parser().parse_args([
                "problems", "show", "--level", "2", "--category", "0",
                "--track", "0", "--set", "0", "--program-id", "9866",
                "--captcha-dir", tmp,
            ])
            with unittest.mock.patch.object(
                cli.problem_show_cmd, "require_client", return_value=object()
            ), unittest.mock.patch.object(
                problems, "get_problem_detail", return_value=detail
            ), unittest.mock.patch.object(session, "save_cookies"), \
                 redirect_stdout(out), redirect_stderr(err):
                code = cli.cmd_problems_show(args)
            self.assertEqual(code, 0, err.getvalue())
            saved = list(Path(tmp).glob("*.png"))
            self.assertEqual(len(saved), 1)
            self.assertEqual(saved[0].read_bytes(), PNG_BYTES)
            self.assertIn(str(saved[0]), out.getvalue())


if __name__ == "__main__":
    unittest.main()
