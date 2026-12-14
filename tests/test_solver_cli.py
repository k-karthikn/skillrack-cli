"""CLI parser tests for `problems solve`."""

from __future__ import annotations

import unittest

from skillrack_cli import cli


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
