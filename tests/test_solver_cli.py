"""CLI parser tests for `problems solve`."""

from __future__ import annotations

import io
import unittest
import unittest.mock
from contextlib import redirect_stderr

from skillrack import cli, solver
from skillrack.cli import solver_cmds
from tests.fixtures_editor import FREE_EDITOR_HTML


class SolveParserTests(unittest.TestCase):
    def test_solve_parses(self) -> None:
        args = cli.build_parser().parse_args(
            ["problems", "solve", "--level", "2", "--category", "0",
             "--track", "1", "--set", "0", "--program-id", "9862",
             "--blanks", "void,int N", "--custom-input", "5",
             "--custom-expected", "1 2", "--captcha", "58"]
        )
        self.assertEqual(args.func, cli.cmd_problems_solve)
        self.assertEqual(args.program_id, 9862)
        self.assertEqual(args.blanks, "void,int N")
        self.assertFalse(args.save_only)
        self.assertEqual(args.timeout, 180)


class SaveOnlyGuardTests(unittest.TestCase):
    def test_save_only_without_code_refuses(self) -> None:
        args = cli.build_parser().parse_args(
            ["problems", "solve", "--level", "2", "--category", "0",
             "--track", "0", "--set", "0", "--program-id", "9862",
             "--save-only"]
        )
        editor = solver.parse_editor(FREE_EDITOR_HTML)
        err = io.StringIO()
        with unittest.mock.patch.object(
            solver, "save_solution"
        ) as save, redirect_stderr(err):
            code = solver_cmds._submit(
                object(), editor, args, language="C", inputs=(None, None, None)
            )
        self.assertEqual(code, 2)
        save.assert_not_called()
        self.assertIn("save needs code", err.getvalue())


class SolutionParserTests(unittest.TestCase):
    def test_solution_parses(self) -> None:
        args = cli.build_parser().parse_args(
            ["problems", "solution", "--level", "2", "--category", "0",
             "--track", "0", "--set", "0", "--program-id", "7870",
             "--lang", "Python3"]
        )
        self.assertEqual(args.func, cli.cmd_problems_solution)
        self.assertEqual(args.lang, "Python3")


if __name__ == "__main__":
    unittest.main()
