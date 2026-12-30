"""mcqtest CLI: catalogue dispatch, text and JSON output."""

from __future__ import annotations

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from skillrack import cli
from tests.test_mcqtests import _catalog_client


class McqtestCliTests(unittest.TestCase):
    def test_parser(self) -> None:
        args = cli.build_parser().parse_args(
            ["mcqtest", "catalogue", "--category", "Flash Test", "--page", "1"]
        )
        self.assertEqual(args.func, cli.cmd_mcqtest_catalogue)
        self.assertEqual(args.category, "Flash Test")
        self.assertEqual(args.page, 1)

    def test_catalogue_text(self) -> None:
        client, _ = _catalog_client()
        args = cli.build_parser().parse_args(["mcqtest", "catalogue"])
        out, err = io.StringIO(), io.StringIO()
        with mock.patch(
            "skillrack.cli.context.require_client", return_value=client
        ), redirect_stdout(out), redirect_stderr(err):
            code = cli.cmd_mcqtest_catalogue(args)
        self.assertEqual(code, 0, err.getvalue())
        self.assertIn("CHAIN RULE - 001 (Easy | 10 mins)", out.getvalue())
        self.assertIn("BLOOD RELATIONSHIP-FL-001", out.getvalue())

    def test_catalogue_json(self) -> None:
        client, _ = _catalog_client()
        args = cli.build_parser().parse_args(
            ["mcqtest", "catalogue", "--json", "--page", "1"]
        )
        out = io.StringIO()
        with mock.patch(
            "skillrack.cli.context.require_client", return_value=client
        ), redirect_stdout(out):
            code = cli.cmd_mcqtest_catalogue(args)
        self.assertEqual(code, 0)
        rows = json.loads(out.getvalue())
        self.assertEqual([r["row"] for r in rows], [2, 3])


if __name__ == "__main__":
    unittest.main()
