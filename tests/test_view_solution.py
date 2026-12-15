"""Offline tests: View Solution in lib (solver/site), CLI, interactive."""

from __future__ import annotations

import io
import unittest
import unittest.mock
from contextlib import redirect_stdout
from types import SimpleNamespace

import httpx

from skillrack import Skillrack, solver
from skillrack.site_solution import fetch_solution

LANGS = [
    solver.Language(value="2", label="C ( gcc 8.x)"),
    solver.Language(value="7", label="Python3 (3.12)"),
    solver.Language(value="9", label="CPP23 (23)"),
]
SOLUTIONS = {"C": "c-code", "Python3": "py-code", "CPP23": "cpp-code"}


def fake_editor(solutions=None):
    return SimpleNamespace(kind="free", languages=LANGS,
                           solutions=dict(SOLUTIONS if solutions is None
                                          else solutions),
                           blank_fields=[])


class SolutionsForTests(unittest.TestCase):

    def test_no_lang_returns_all(self) -> None:
        self.assertEqual(solver.solutions_for(fake_editor()), SOLUTIONS)

    def test_filter_by_label_value_and_prefix(self) -> None:
        ed = fake_editor()
        self.assertEqual(solver.solutions_for(ed, "Python3"), {"Python3": "py-code"})
        self.assertEqual(solver.solutions_for(ed, "py"), {"Python3": "py-code"})
        self.assertEqual(solver.solutions_for(ed, "7"), {"Python3": "py-code"})

    def test_c_does_not_match_cpp(self) -> None:
        self.assertEqual(solver.solutions_for(fake_editor(), "c"), {"C": "c-code"})

    def test_missing_language_is_empty(self) -> None:
        self.assertEqual(solver.solutions_for(fake_editor(), "Java"), {})


class ViewSolutionApiTests(unittest.TestCase):

    def test_view_solution_opens_editor_and_filters(self) -> None:
        with unittest.mock.patch("skillrack.solver.api.open_editor",
                                 return_value=fake_editor()) as opened:
            result = solver.view_solution(object(), 2, 0, 0, 0,
                                          program_id=7870, lang="Python3")
        self.assertEqual(result, {"Python3": "py-code"})
        self.assertEqual(opened.call_args.kwargs["program_id"], 7870)

    def test_no_solution_rendered_is_empty_dict(self) -> None:
        with unittest.mock.patch("skillrack.solver.api.open_editor",
                                 return_value=fake_editor(solutions={})):
            self.assertEqual(solver.view_solution(object(), 2, 0, 0, 0), {})


class FacadeFetchTests(unittest.TestCase):

    def fake_site(self):
        calls: dict = {}

        def mirror(*_a, **kwargs):
            calls["mirror"] = kwargs

        return SimpleNamespace(
            client=object(), problem_button=lambda *a, **k: "btn-1",
            mirror=mirror, save=lambda: calls.setdefault("saved", True)), calls

    def test_fetch_mirrors_before_reading(self) -> None:
        site, calls = self.fake_site()
        with unittest.mock.patch("skillrack.site_solution.solver.view_solution",
                                 return_value={"C": "x"}) as view:
            result = fetch_solution(
                site, "watcher", 2, 0, 0, 0, problem_index=None,
                program_id=7870, lang="C", captcha_answer=None,
                captcha_prompt=None, captcha_out=None, captcha_dir=None)
        self.assertEqual(result, {"C": "x"})
        self.assertEqual(calls["mirror"]["final_button_id"], "btn-1")
        self.assertTrue(calls["saved"])
        self.assertEqual(view.call_args.kwargs["lang"], "C")

    def test_facade_solution_delegates(self) -> None:
        site = Skillrack(client=httpx.Client(base_url="https://www.skillrack.com"))
        with unittest.mock.patch.object(Skillrack, "save", lambda self: None), \
                unittest.mock.patch(
                    "skillrack.site_solution.solver.view_solution",
                    return_value={"Python3": "py"}) as view:
            result = site.solution(2, 0, 0, 0, program_id=7870, lang="Python3")
        self.assertEqual(result, {"Python3": "py"})
        self.assertEqual(view.call_args.args[1:5], (2, 0, 0, 0))


if __name__ == "__main__":
    unittest.main()
