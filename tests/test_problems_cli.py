"""CLI parser tests for the problems subcommands."""

from __future__ import annotations

import unittest

from skillrack_cli import cli


class CliParserTests(unittest.TestCase):
    def test_problems_show_parses_program_id(self) -> None:
        args = cli.build_parser().parse_args(
            ["problems", "show", "--level", "2", "--category", "0",
             "--track", "0", "--set", "0", "--program-id", "9866"]
        )
        self.assertEqual(args.func, cli.cmd_problems_show)
        self.assertEqual(args.program_id, 9866)
        self.assertIsNone(args.problem)

    def test_problems_show_rejects_both_selectors(self) -> None:
        with self.assertRaises(SystemExit):
            cli.build_parser().parse_args(
                ["problems", "show", "--level", "2", "--category", "0",
                 "--track", "0", "--set", "0", "--problem", "0",
                 "--program-id", "9866"]
            )


if __name__ == "__main__":
    unittest.main()
