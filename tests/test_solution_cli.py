"""Offline tests: View Solution in CLI + interactive mode (no network)."""

from __future__ import annotations

import argparse
import io
import tempfile
import unittest
import unittest.mock
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace

from skillrack import cli, session, solver
from skillrack.cli import interactive_problems, solution_cmds
from tests.test_interactive import FakePrompter
from tests.test_view_solution import fake_editor


class CliSolutionTests(unittest.TestCase):

    def run_cli(self, lang):
        args = argparse.Namespace(
            level=2, category=0, track=0, set_index=0, problem=None,
            program_id=7870, lang=lang, captcha=None, captcha_out=None,
            captcha_dir=None, watch=False, watch_dir="watch-shots")
        out = io.StringIO()
        with unittest.mock.patch.object(
                solution_cmds, "require_client", return_value=object()), \
                unittest.mock.patch.object(
                    solver, "open_editor", return_value=fake_editor()), \
                unittest.mock.patch.object(session, "save_cookies"), \
                redirect_stdout(out):
            code = cli.cmd_problems_solution(args)
        return code, out.getvalue()

    def test_cli_prints_filtered_language(self) -> None:
        code, text = self.run_cli("Python3")
        self.assertEqual(code, 0)
        self.assertIn("--- Python3 ---", text)
        self.assertIn("py-code", text)
        self.assertNotIn("c-code", text)

    def test_cli_missing_language_reports_available(self) -> None:
        code, text = self.run_cli("Java")
        self.assertEqual(code, 1)
        self.assertIn("available: C, Python3, CPP23", text)


class InteractiveViewTests(unittest.TestCase):

    def run_solve(self, view_answer: bool):
        editor = fake_editor(solutions={"Python3": "print(42)"})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sol.py"
            path.write_text("print(42)\n")
            prompter = FakePrompter([view_answer, str(path), True])
            out = io.StringIO()
            with unittest.mock.patch.object(
                    interactive_problems.solver, "open_editor",
                    return_value=editor), \
                    unittest.mock.patch.object(
                        interactive_problems.solver, "run_solution",
                        return_value=SimpleNamespace(
                            success=True, text="PASS")) as ran, \
                    redirect_stdout(out):
                interactive_problems._solve(
                    object(), prompter, level=2, category=0, track=0,
                    set_index=0, problem_index=None, program_id=7870,
                    preset_solution=None, preset_blanks=None)
        return out.getvalue(), ran

    def test_view_solution_prints_code_then_solves(self) -> None:
        text, ran = self.run_solve(view_answer=True)
        self.assertIn("view solutions available: Python3", text)
        self.assertIn("--- Python3 ---", text)
        self.assertIn("print(42)", text)
        ran.assert_called_once()

    def test_declining_view_skips_solution_output(self) -> None:
        text, ran = self.run_solve(view_answer=False)
        self.assertNotIn("--- Python3 ---", text)
        ran.assert_called_once()


if __name__ == "__main__":
    unittest.main()
