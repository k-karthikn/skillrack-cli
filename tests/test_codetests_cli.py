"""codetest CLI: list/solve dispatch, consent gate, solutions file."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from skillrack import cli
from tests.test_codetests import _flow_client


class CodetestCliTests(unittest.TestCase):
    def test_parser(self) -> None:
        args = cli.build_parser().parse_args(["codetest", "list"])
        self.assertEqual(args.func, cli.cmd_codetest_list)
        args = cli.build_parser().parse_args(
            ["codetest", "solve", "--ref", "15070268", "--yes"]
        )
        self.assertEqual(args.func, cli.cmd_codetest_solve)
        self.assertEqual(args.ref, 15070268)
        self.assertTrue(args.yes)

    def test_list(self) -> None:
        client, _ = _flow_client()
        args = cli.build_parser().parse_args(["codetest", "list"])
        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch("skillrack.cli.context.require_client", return_value=client),
            redirect_stdout(out),
            redirect_stderr(err),
        ):
            code = cli.cmd_codetest_list(args)
        self.assertEqual(code, 0, err.getvalue())
        self.assertIn("Programming Test - 1434", out.getvalue())
        self.assertIn("ref=15070268", out.getvalue())

    def test_solve_requires_yes(self) -> None:
        args = cli.build_parser().parse_args(["codetest", "solve"])
        err = io.StringIO()
        with redirect_stderr(err):
            code = cli.cmd_codetest_solve(args)
        self.assertEqual(code, 2)
        self.assertIn("--yes", err.getvalue())

    def test_solve_with_yes(self) -> None:
        client, _ = _flow_client()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "solutions.json"
            path.write_text(
                json.dumps({"12114": "print('a')", "12115": "print('b')"}),
                encoding="utf-8",
            )
            args = cli.build_parser().parse_args(
                ["codetest", "solve", "--yes", "--solutions-file", str(path)]
            )
            self._assert_solve(client, args)

    def _assert_solve(self, client, args) -> None:
        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch("skillrack.cli.context.require_client", return_value=client),
            mock.patch(
                "skillrack.solver.captcha_entry.solve_captcha_png", return_value=48
            ),
            redirect_stdout(out),
            redirect_stderr(err),
        ):
            code = cli.cmd_codetest_solve(args)
        self.assertEqual(code, 0, err.getvalue())
        self.assertIn("passed: 12114", out.getvalue())
        self.assertIn("passed: 12115", out.getvalue())
        self.assertIn("successfully completed", out.getvalue())

    def test_solutions_file(self) -> None:
        client, _ = _flow_client()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "solutions.json"
            path.write_text(json.dumps({"999": "print(1)"}), encoding="utf-8")
            args = cli.build_parser().parse_args(
                ["codetest", "solve", "--yes", "--solutions-file", str(path)]
            )
            captured = {}

            def fake_solve(c, **kwargs):
                captured.update(kwargs)
                return []

            out = io.StringIO()
            with (
                mock.patch("skillrack.cli.context.require_client", return_value=client),
                mock.patch("skillrack.codetests.solve_test", side_effect=fake_solve),
                redirect_stdout(out),
            ):
                code = cli.cmd_codetest_solve(args)
            self.assertEqual(code, 0)
            self.assertEqual(captured["solutions"], {999: "print(1)"})
            path.write_text("not json", encoding="utf-8")
            err = io.StringIO()
            with redirect_stderr(err):
                code = cli.cmd_codetest_solve(args)
            self.assertEqual(code, 2)
            self.assertIn("invalid --solutions-file", err.getvalue())


if __name__ == "__main__":
    unittest.main()
