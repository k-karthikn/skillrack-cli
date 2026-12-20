"""Mirror + solver action methods of the Skillrack facade.

Mixed into ``Skillrack`` (site.py) to keep each module small; the methods
use ``self.client`` and ``self.save()`` from the facade.
"""

from __future__ import annotations

import httpx

from . import solver
from .site_mirror import final_button, mirror_after, resolve_button
from .site_mirror import show_submitted as _show_submitted
from .site_solution import fetch_solution


class ActionMethods:
    client: httpx.Client

    def _mirror(self, watcher, **kwargs) -> None:
        mirror_after(self.client, watcher, **kwargs)

    def mirror(self, watcher, level: int, category: int, track: int,
               set_index: int, *, problem_index=None, program_id=None,
               final_button_id: str | None = None) -> None:
        """Drill the watch browser to a problem. Resolve the button first."""
        self._mirror(watcher, level=level, category=category, track=track,
                     set_index=set_index, problem_index=problem_index,
                     program_id=program_id, editor=True,
                     final_button_id=final_button_id)

    def problem_button(self, level: int, category: int, track: int,
                       set_index: int, *, problem_index=None,
                       program_id=None) -> str:
        """Button id for a problem; resolve BEFORE a solving run removes it."""
        return final_button(self.client, level=level, category=category,
                            track=track, set_index=set_index,
                            problem_index=problem_index, program_id=program_id)

    def show_submitted(self, watcher, *, code: str | None = None,
                       blanks: list[str] | None = None) -> None:
        """Display submitted code/blanks in the watch browser's editor."""
        _show_submitted(watcher, code=code, blanks=blanks)

    def open_problem(self, level: int, category: int, track: int,
                     set_index: int, *, problem_index=None, program_id=None,
                     captcha_answer=None, captcha_prompt=None,
                     captcha_out=None, captcha_dir=None, watcher=None):
        editor = solver.open_editor(
            self.client, level, category, track, set_index,
            problem_index=problem_index, program_id=program_id,
            captcha_answer=captcha_answer, captcha_prompt=captcha_prompt,
            captcha_out=captcha_out, captcha_dir=captcha_dir)
        self._mirror(watcher, level=level, category=category, track=track,
                     set_index=set_index, problem_index=problem_index,
                     program_id=program_id, editor=True)
        return editor

    def solve_problem(self, level: int, category: int, track: int,
                      set_index: int, *, problem_index=None, program_id=None,
                      code=None, blanks=None, custom=None, captcha_answer=None,
                      captcha_prompt=None, captcha_out=None, captcha_dir=None,
                      watcher=None):
        """Open + run (marks solved). ``CaptchaRequired`` carries the PNG path."""
        final = None
        if watcher is not None:
            final = resolve_button(
                self, level=level, category=category, track=track,
                set_index=set_index, problem_index=problem_index,
                program_id=program_id)
        self.mirror(watcher, level, category, track, set_index,
                    problem_index=problem_index, program_id=program_id,
                    final_button_id=final)
        editor = solver.open_editor(
            self.client, level, category, track, set_index,
            problem_index=problem_index, program_id=program_id,
            captcha_answer=captcha_answer, captcha_prompt=captcha_prompt,
            captcha_out=captcha_out, captcha_dir=captcha_dir)
        result = solver.run_solution(
            self.client, editor, code=code, blanks=blanks, custom=custom)
        self.show_submitted(watcher, code=code, blanks=blanks)
        self.save()
        return result

    def solution(self, level: int, category: int, track: int, set_index: int,
                 *, problem_index=None, program_id=None, lang=None,
                 captcha_answer=None, captcha_prompt=None, captcha_out=None,
                 captcha_dir=None, watcher=None) -> dict[str, str]:
        """View Solution code by language (opens editor; saves/runs nothing)."""
        return fetch_solution(
            self, watcher, level, category, track, set_index,
            problem_index=problem_index, program_id=program_id, lang=lang,
            captcha_answer=captcha_answer, captcha_prompt=captcha_prompt,
            captcha_out=captcha_out, captcha_dir=captcha_dir)
