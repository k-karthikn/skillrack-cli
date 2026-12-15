"""Captcha fallback store + gate tests (save PNG, prompt/retry, CLI non-fatal)."""

from __future__ import annotations

import io
import os
import sys
import tempfile
import unittest
import unittest.mock
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import httpx

from skillrack_cli import cli, problems, solver
from skillrack_cli.solver import captcha_entry, captcha_store
from tests.fixtures_detail import DETAIL_HTML, PNG_BYTES
from tests.fixtures_editor import MULTIFIB_EDITOR_HTML
from tests.support import make_client


def _editor_handler(request: httpx.Request) -> httpx.Response:
    if request.method == "POST" and "capval" in request.read().decode():
        return httpx.Response(200, text=MULTIFIB_EDITOR_HTML)
    return httpx.Response(500, text="unexpected")


class CaptchaStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self._old_env = dict(os.environ)
        os.environ["SKILLRACK_CAPTCHA_DIR"] = str(Path(self._tmp.name) / "shots")

    def tearDown(self) -> None:
        os.environ.clear()
        os.environ.update(self._old_env)
        self._tmp.cleanup()

    def test_default_dir_saves_unique_png(self) -> None:
        first = captcha_store.save_captcha_image(PNG_BYTES, program_id=9862)
        second = captcha_store.save_captcha_image(PNG_BYTES, program_id=9862)
        self.assertNotEqual(first, second)
        self.assertEqual(first.parent, Path(self._tmp.name) / "shots")
        self.assertEqual(first.read_bytes(), PNG_BYTES)
        self.assertIn("9862", first.name)

    def test_exact_out_path(self) -> None:
        target = Path(self._tmp.name) / "sub" / "exact.png"
        saved = captcha_store.save_captcha_out(PNG_BYTES, target)
        self.assertEqual(saved, target)
        self.assertEqual(target.read_bytes(), PNG_BYTES)


class CaptchaGateTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.out = Path(self._tmp.name) / "saved.png"
        self.detail = problems.parse_problem_detail(DETAIL_HTML)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _submit(self, **kwargs):
        return captcha_entry.submit_captcha(
            make_client(_editor_handler), DETAIL_HTML, self.detail,
            None, kwargs.pop("captcha_prompt", None),
            "/faces/candidate/codeprogram.xhtml", **kwargs,
        )

    def test_no_prompt_saves_and_raises_with_usable_path(self) -> None:
        with unittest.mock.patch.object(
            captcha_entry, "solve_captcha_png", return_value=None
        ):
            with self.assertRaises(solver.CaptchaRequired) as ctx:
                self._submit(captcha_out=self.out)
        exc = ctx.exception
        self.assertEqual(exc.image_path, self.out)
        self.assertTrue(self.out.exists())
        self.assertEqual(self.out.read_bytes(), PNG_BYTES)
        self.assertIn(str(self.out), str(exc))

    def test_prompt_receives_challenge_and_answer_submits(self) -> None:
        seen = []

        def prompt(challenge):
            seen.append(challenge)
            self.assertTrue(challenge.image_path.exists())
            self.assertEqual(challenge.directory, self.out.parent)
            return 48

        with unittest.mock.patch.object(
            captcha_entry, "solve_captcha_png", return_value=None
        ):
            editor = self._submit(
                captcha_prompt=prompt, captcha_out=self.out
            )
        self.assertEqual(editor.kind, "multifib")
        self.assertEqual(len(seen), 1)
        self.assertEqual(bytes(seen[0]), PNG_BYTES)

    def test_prompt_skip_still_raises_nonfatal_challenge(self) -> None:
        with unittest.mock.patch.object(
            captcha_entry, "solve_captcha_png", return_value=None
        ):
            with self.assertRaises(solver.CaptchaRequired) as ctx:
                self._submit(
                    captcha_prompt=lambda c: None, captcha_out=self.out
                )
        self.assertTrue(ctx.exception.image_path.exists())

    def test_cli_editor_captcha_skip_is_clean_failure_not_traceback(self) -> None:
        out, err = io.StringIO(), io.StringIO()
        from tests.test_facade import _handler

        with unittest.mock.patch.object(
            captcha_entry, "solve_captcha_png", return_value=None
        ), unittest.mock.patch.object(
            cli.editor_cmds, "require_client", return_value=make_client(_handler)
        ), unittest.mock.patch("sys.stdin") as stdin, \
             redirect_stdout(out), redirect_stderr(err):
            stdin.isatty.return_value = False
            code = cli.cmd_problems_editor(cli.build_parser().parse_args([
                "problems", "editor", "--level", "2", "--category", "0",
                "--track", "0", "--set", "0", "--program-id", "9862",
                "--captcha-out", str(self.out),
            ]))
        self.assertEqual(code, 1)
        self.assertTrue(self.out.exists())
        self.assertIn(str(self.out), err.getvalue())


