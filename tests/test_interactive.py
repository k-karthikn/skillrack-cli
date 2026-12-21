"""Interactive-mode tests with a fake prompter (no terminal, no network)."""

from __future__ import annotations

import io
import unittest
import unittest.mock
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from skillrack import cli, problems, solver
from skillrack.cli import interactive, interactive_problems
from tests.support import FakePrompter

LEVEL = problems.Level(label="Level 2", lev=2, href="/x")
CATEGORY = problems.Category(
    index=0, title="Cat Zero", description="", label=None, button_id="b1"
)
TRACK = problems.Track(index=0, title="Track Zero", description="", button_id="b2")
PROGRAM_SET = problems.ProgramSet(
    index=0, title="SET 001", language="C", challenges_count=1, button_id="b3"
)
PROBLEM = problems.Problem(
    index=0, title="Prob One", program_id=111, solved_by=5, button_id="b4"
)
DETAIL = problems.ProblemDetail(
    program_id=111,
    title="Prob One",
    set_title="SET 001",
    time_limit_ms=4000,
    statement="Statement text here.\n\nExample program:\ncode",
    captcha_present=True,
    captcha_png=None,
)


class ProgrammingFlowTests(unittest.TestCase):
    def test_drilldown_shows_statement_then_back(self) -> None:
        prompter = FakePrompter([
            "Level 2 (lev=2)", "Cat Zero", "Track Zero", "SET 001",
            "[111] Prob One", "Back",
        ])
        out = io.StringIO()
        empty_solved = problems.SolvedList(kind="tracks", total=0, rows=[])
        with unittest.mock.patch("skillrack.cli.interactive_problems.fetch_solved",
                                 return_value=empty_solved), \
             unittest.mock.patch.object(problems, "list_levels", return_value=[LEVEL]), \
             unittest.mock.patch.object(problems, "list_categories", return_value=[CATEGORY]), \
             unittest.mock.patch.object(problems, "list_tracks", return_value=[TRACK]), \
             unittest.mock.patch.object(problems, "list_sets", return_value=[PROGRAM_SET]), \
             unittest.mock.patch.object(problems, "list_problems_cached", return_value=[PROBLEM]), \
             unittest.mock.patch.object(problems, "get_problem_detail", return_value=DETAIL), \
             redirect_stdout(out):
            interactive_problems.programming_flow(object(), prompter)
        self.assertIn("Statement text here.", out.getvalue())
        self.assertEqual(prompter.answers, [])


class SetLabelTests(unittest.TestCase):
    def test_tags(self) -> None:
        sets = [
            PROGRAM_SET,
            problems.ProgramSet(index=1, title="Part Set", language="C",
                                  challenges_count=5, button_id="b9"),
            problems.ProgramSet(index=2, title="Learning Set", language="Java",
                                  challenges_count=9, button_id="b10", status="learning"),
        ]
        labels = interactive_problems.set_labels(
            sets, {"SET 001": 1, "Part Set": 2}
        )
        self.assertEqual(labels[0], "[COMPLETED] SET 001")
        self.assertEqual(labels[1], "[PARTIAL 2/5] Part Set")
        self.assertEqual(labels[2], "[LEARNING] Learning Set")


class HomeLoopTests(unittest.TestCase):
    def test_pause_after_action_before_next_prompt(self) -> None:

        prompter = FakePrompter(["Profile", "", "Exit"])
        out = io.StringIO()
        with unittest.mock.patch.object(
            interactive, "_profile_menu", return_value=True
        ), unittest.mock.patch.object(interactive.session, "save_cookies"), \
             redirect_stdout(out):
            code = interactive.run_interactive(object(), prompter)
        self.assertEqual(code, 0)
        self.assertEqual(prompter.answers, [])


class MultifibSourceTests(unittest.TestCase):
    def test_solver_error_not_printed_to_stdout(self) -> None:
        from skillrack.cli import interactive_solve

        out, err = io.StringIO(), io.StringIO()
        with unittest.mock.patch.object(
            interactive_solve.solver, "open_editor",
            side_effect=solver.SolverError("boom"),
        ), redirect_stdout(out), redirect_stderr(err):
            result = interactive_solve._open_editor(
                object(), FakePrompter([]), interactive_solve.solver,
                level=1, category=0, track=0, set_index=0,
                problem_index=None, program_id=1,
            )
        self.assertIsNone(result)
        self.assertEqual(out.getvalue(), "")
        self.assertIn("boom", err.getvalue())

    def test_multifib_does_not_prompt_for_solution_file(self) -> None:
        from skillrack.cli import interactive_solve
        from tests.fixtures_editor import MULTIFIB_EDITOR_HTML

        editor = solver.parse_editor(MULTIFIB_EDITOR_HTML)
        prompter = FakePrompter(["void, int N"])
        chosen = interactive_solve._select_source(prompter, editor, None, None)
        self.assertEqual(chosen, (None, ["void", "int N"]))
        self.assertEqual(prompter.answers, [])


class CompletedLessonTests(unittest.TestCase):
    def test_completed_chapter_does_not_offer_solve(self) -> None:
        class _Recorder:
            def __init__(self) -> None:
                self.choices: list[str] = []

            def select(self, message, choices):
                self.choices = list(choices)
                return "Back"

        prompter = _Recorder()
        completed = problems.ProgramSet(
            index=0, title="SET 001", language="C", challenges_count=1,
            button_id="b3", status="completed",
        )
        with unittest.mock.patch.object(
            interactive_problems, "_fetch", return_value=DETAIL
        ), redirect_stdout(io.StringIO()):
            interactive_problems._lesson_flow(
                object(), prompter, category=0, track=0, set_index=0,
                program_set=completed, preset_solution=None,
                preset_blanks=None,
            )
        self.assertEqual(prompter.choices, ["Back"])


class PickRobustnessTests(unittest.TestCase):
    def test_fuzzy_none_is_back_not_crash(self) -> None:
        import types

        stub = types.SimpleNamespace(fuzzy=lambda m, choices: None)
        self.assertEqual(interactive_problems._pick(stub, "X:", ["a", "b"]), -1)


class BareInvocationTests(unittest.TestCase):
    def test_no_args_non_tty_prints_help(self) -> None:
        out = io.StringIO()
        with unittest.mock.patch("sys.stdin") as stdin:
            stdin.isatty.return_value = False
            with redirect_stdout(out):
                code = cli.main([])
        self.assertEqual(code, 0)
        self.assertIn("usage:", out.getvalue())


class InteractiveCaptchaFallbackTests(unittest.TestCase):
    def test_captcha_required_returns_to_menu_not_crash(self) -> None:
        err = io.StringIO()
        exc = solver.CaptchaRequired(
            "raw image saved to /tmp/cap.png",
            image_path=Path("/tmp/cap.png"), directory=Path("/tmp"),
        )
        with unittest.mock.patch.object(
            interactive_problems.solver, "open_editor", side_effect=exc
        ), redirect_stderr(err), redirect_stdout(io.StringIO()):
            interactive_problems._solve(
                object(), FakePrompter([]), level=2, category=0, track=0,
                set_index=0, problem_index=None, program_id=9862,
                preset_solution=None, preset_blanks=None,
            )
        self.assertIn("/tmp/cap.png", err.getvalue())


class TeamMedalsDispatchTests(unittest.TestCase):
    def test_home_loop_dispatches_team_medals(self) -> None:
        prompter = FakePrompter(["Team Medals", "", "Exit"])
        with unittest.mock.patch.object(
            interactive, "_medals_menu", return_value=True
        ) as menu, unittest.mock.patch.object(
            interactive.session, "save_cookies"
        ):
            code = interactive.run_interactive(object(), prompter)
        self.assertEqual(code, 0)
        menu.assert_called_once()


if __name__ == "__main__":
    unittest.main()
