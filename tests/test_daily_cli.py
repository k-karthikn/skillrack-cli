"""Daily CLI + generated-code-field payload tests (mock transport)."""

from __future__ import annotations

import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock
from urllib.parse import parse_qs

import httpx

from skillrack import cli, solver
from skillrack.cli import daily_cmds
from tests.fixtures_daily import (
    DAILY_COMPLETED_HTML,
    DAILY_DETAIL_HTML,
    DAILY_EDITOR_HTML,
    DAILY_GATE_HTML,
)
from tests.support import VS_UPDATE, make_client
from tests.support import partial_xml as _partial


class DynamicEditorPayloadTests(unittest.TestCase):
    def test_run_uses_generated_code_field(self) -> None:
        editor = solver.parse_editor(DAILY_EDITOR_HTML)
        sources: list[dict] = []

        def handler(request: httpx.Request) -> httpx.Response:
            body = parse_qs(request.read().decode())
            sources.append(body)
            source = body.get("jakarta.faces.source", [""])[0]
            if source == "snappoll":
                return httpx.Response(200, text=_partial({VS_UPDATE: "VS1"}))
            if source == "j_id_99":
                return httpx.Response(
                    200,
                    text=_partial({"progresspanel": "Please wait...", VS_UPDATE: "VS2"}),
                )
            return httpx.Response(
                200,
                text=_partial({
                    "progresspanel": (
                        "Great! Your code has passed. SUCCESS "
                        "Congratulations! Your Code has passed."
                    ),
                    VS_UPDATE: "VS3",
                }),
            )

        result = solver.run_solution(
            make_client(handler), editor, code="int main(){}", sleep=lambda _s: None
        )
        self.assertTrue(result.success)
        snap, run = sources[0], sources[1]
        self.assertEqual(snap["nzqydny1797758772869"], ["int main(){}"])
        self.assertEqual(
            snap["jakarta.faces.partial.execute"],
            ["nzqydny1797758772869 snappoll"],
        )
        self.assertEqual(run["nzqydny1797758772869"], ["int main(){}"])
        self.assertEqual(
            run["jakarta.faces.partial.execute"],
            ["nzqydny1797758772869 langs customtcpanel j_id_99"],
        )

    def test_save_uses_generated_code_field(self) -> None:
        editor = solver.parse_editor(DAILY_EDITOR_HTML)
        seen: list[dict] = []

        def handler(request: httpx.Request) -> httpx.Response:
            seen.append(parse_qs(request.read().decode()))
            return httpx.Response(
                200,
                text=_partial({"srmsg": "Code saved successfully.", VS_UPDATE: "VS9"}),
            )

        text = solver.save_solution(make_client(handler), editor, "int main(){}")
        self.assertIn("saved successfully", text)
        self.assertEqual(len(seen), 2)
        save = seen[1]
        self.assertEqual(save["nzqydny1797758772869"], ["int main(){}"])
        self.assertEqual(
            save["jakarta.faces.partial.execute"],
            ["nzqydny1797758772869 j_id_98"],
        )


class DailyCliTests(unittest.TestCase):
    def test_parser_defaults(self) -> None:
        args = cli.build_parser().parse_args(["daily", "show"])
        self.assertEqual(args.func, cli.cmd_daily_show)
        self.assertEqual(args.kind, "DC")
        args = cli.build_parser().parse_args(["daily", "open", "--kind", "DT"])
        self.assertEqual(args.func, cli.cmd_daily_open)
        args = cli.build_parser().parse_args(
            ["daily", "solve", "--kind", "DT", "--code", "x=1", "--captcha", "5"]
        )
        self.assertEqual(args.func, cli.cmd_daily_solve)
        self.assertFalse(hasattr(args, "watch"))

    def _run_show(self, html: str) -> tuple[int, str, str]:
        args = cli.build_parser().parse_args(["daily", "show", "--kind", "DC"])
        out, err = io.StringIO(), io.StringIO()

        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, text=html)

        with mock.patch(
            "skillrack.cli.context.require_client",
            return_value=make_client(handler),
        ), redirect_stdout(out), redirect_stderr(err):
            code = daily_cmds.cmd_daily_show(args)
        return code, out.getvalue(), err.getvalue()

    def test_show_challenge_prints_program(self) -> None:
        code, out, _ = self._run_show(DAILY_DETAIL_HTML)
        self.assertEqual(code, 0)
        self.assertIn("Daily Challenge (DC)", out)
        self.assertIn("ProgramID: 8400", out)
        self.assertIn("captcha: present", out)

    def test_show_completed_is_not_an_error(self) -> None:
        code, out, _ = self._run_show(DAILY_COMPLETED_HTML)
        self.assertEqual(code, 0)
        self.assertIn("already completed today", out)

    def test_show_gate_fails_with_message(self) -> None:
        code, _, err = self._run_show(DAILY_GATE_HTML)
        self.assertEqual(code, 1)
        self.assertIn("512/600", err)


if __name__ == "__main__":
    unittest.main()
