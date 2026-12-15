"""Offline checks for the run step of user_scripts (no network)."""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "user_scripts"))

import easy_run  # noqa: E402


def editor(kind: str = "free", language: str | None = "7", initial: str = ""):
    languages = ([SimpleNamespace(value="7", label="Python3 (3.12)")]
                 if language else [])
    return SimpleNamespace(kind=kind, languages=languages, initial_code=initial,
                           selected_language=language, blank_fields=["a"])


class SolveOneTests(unittest.TestCase):

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        (self.dir / "10.py").write_text("print(1)\n")
        self.args = SimpleNamespace(level=2, solutions_dir=self.dir,
                                    allow_replace=False)
        self.row = {"program_id": 10, "category": 0, "track": 1,
                    "set_index": 2, "title": "T", "solved_by": 5}
        self.calls: dict = {}

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def fake_site(self):
        def problem(*_a, **_k):
            self.calls["statement_asked"] = True
            return SimpleNamespace(statement="statement")

        def mirror(*_a, **kwargs):
            self.calls.setdefault("order", []).append("mirror")
            self.calls["mirror"] = kwargs

        def problem_button(*_a, **kwargs):
            if getattr(self, "button_error", None) is not None:
                raise self.button_error
            return f"btn-{kwargs['program_id']}"

        def show_submitted(*_a, **kwargs):
            self.calls.setdefault("order", []).append("show")
            self.calls["shown"] = kwargs

        return SimpleNamespace(client=object(), problem=problem, mirror=mirror,
                               problem_button=problem_button,
                               show_submitted=show_submitted,
                               save=lambda: self.calls.setdefault("saved", True))

    def fake_run(self, _client, _editor, **kwargs):
        self.calls.setdefault("order", []).append("run")
        self.calls.update(kwargs)
        return SimpleNamespace(success=True, text="PASS")

    def test_python_runs_with_resolved_language(self) -> None:
        with patch.object(easy_run.solver, "open_editor", return_value=editor()), \
                patch.object(easy_run.solver, "run_solution", side_effect=self.fake_run):
            outcome = easy_run.solve_one(self.fake_site(), "watch", self.row, self.args)
        self.assertEqual(outcome, "solved")
        self.assertEqual(self.calls["language"], "7")     # Python3 (3.12)
        self.assertEqual(self.calls["code"], "print(1)\n")
        self.assertIsNone(self.calls["blanks"])
        self.assertEqual(self.calls["mirror"]["program_id"], 10)
        self.assertEqual(self.calls["mirror"]["final_button_id"], "btn-10")
        self.assertEqual(self.calls["order"], ["mirror", "run", "show"])
        self.assertEqual(self.calls["shown"], {"code": "print(1)\n", "blanks": None})
        self.assertTrue(self.calls["saved"])

    def test_multifib_without_blanks_is_skipped(self) -> None:
        with patch.object(easy_run.solver, "open_editor",
                          return_value=editor("multifib")):
            outcome = easy_run.solve_one(self.fake_site(), "watch", self.row, self.args)
        self.assertEqual(outcome, "skipped")
        self.assertNotIn("show", self.calls.get("order", []))  # nothing submitted

    def test_failed_run_reports_failed(self) -> None:
        with patch.object(easy_run.solver, "open_editor", return_value=editor()), \
                patch.object(easy_run.solver, "run_solution",
                             return_value=SimpleNamespace(success=False, text="wrong")):
            outcome = easy_run.solve_one(self.fake_site(), "watch", self.row, self.args)
        self.assertEqual(outcome, "failed")

    def test_captcha_required_skips(self) -> None:
        challenge = easy_run.solver.CaptchaRequired(
            "captcha", image_path=Path("x.png"), directory=Path("."))
        with patch.object(easy_run.solver, "open_editor", side_effect=challenge):
            outcome = easy_run.solve_one(self.fake_site(), "watch", self.row, self.args)
        self.assertEqual(outcome, "skipped")

    def test_missing_payload_prompts_and_skips_on_blank(self) -> None:
        (self.dir / "10.py").unlink()
        with patch("builtins.input", return_value=""), \
                patch.object(easy_run.solver, "open_editor") as opened:
            outcome = easy_run.solve_one(self.fake_site(), "watch", self.row, self.args)
        self.assertEqual(outcome, "skipped")
        self.assertTrue(self.calls["statement_asked"])
        opened.assert_not_called()

    def test_fragment_payload_into_prefilled_editor_is_skipped(self) -> None:
        template = "#include<stdio.h>\nint main()\n{\n}\n"   # pre-filled program
        with patch.object(easy_run.solver, "open_editor",
                          return_value=editor(initial=template)), \
                patch.object(easy_run.solver, "run_solution") as ran:
            outcome = easy_run.solve_one(self.fake_site(), "watch", self.row, self.args)
        self.assertEqual(outcome, "skipped")   # payload has no entry point
        ran.assert_not_called()
        self.assertNotIn("show", self.calls.get("order", []))  # mirror-led, no submit

    def test_whole_program_replaces_the_prefilled_editor(self) -> None:
        (self.dir / "10.py").write_text("def main():\n    print(1)\n\nmain()\n")
        template = "#include<stdio.h>\nint main()\n{\n}\n"
        with patch.object(easy_run.solver, "open_editor",
                          return_value=editor(initial=template)), \
                patch.object(easy_run.solver, "run_solution",
                             side_effect=self.fake_run):
            outcome = easy_run.solve_one(self.fake_site(), "watch", self.row, self.args)
        self.assertEqual(outcome, "solved")
        self.assertIn("def main():", self.calls["code"])   # payload, not the template

    def test_watch_button_failure_still_solves_and_warns(self) -> None:
        self.button_error = easy_run.problems.ProblemsError("not in list")
        err = io.StringIO()
        with patch.object(easy_run.solver, "open_editor", return_value=editor()), \
                patch.object(easy_run.solver, "run_solution", side_effect=self.fake_run), \
                redirect_stderr(err):
            outcome = easy_run.solve_one(self.fake_site(), "watch", self.row, self.args)
        self.assertEqual(outcome, "solved")          # watch must never block a solve
        self.assertIn("watch:", err.getvalue())     # ...but never silently either
        self.assertNotIn("mirror", self.calls.get("order", []))


if __name__ == "__main__":
    unittest.main()
