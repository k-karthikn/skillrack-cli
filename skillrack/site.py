"""Library facade: one Skillrack client over session/problems/solver/stats.

    site = Skillrack(); site.ensure()
    result = site.solve_problem(2, 0, 0, 0, program_id=9862, blanks=[...])
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import httpx

from . import credentials, leaderboards, problems, session, solver, stats
from .problems.learn_harvest import harvest_completed
from .problems.solved import fetch_solved
from .watch import BrowserWatch, watch_session


class Skillrack:
    def __init__(self, client: httpx.Client | None = None, *, watch: bool = False,
                 watch_dir: str | Path = "watch-shots") -> None:
        self.client = client or session.new_client(session.saved_base_url())
        self.watch_enabled = watch
        self.watch_dir = watch_dir
        self._account: session.Account | None = None
    def ensure(self) -> session.Account | None:
        if self._account is None:
            username = credentials.saved_username()
            password = credentials.get_password(username)
            self._account = session.ensure_session(self.client, username, password)
        return self._account
    def whoami(self) -> session.Account | None:
        return self.ensure()

    def save(self) -> None:
        session.save_cookies(self.client)
    @contextmanager
    def watch_context(self) -> Iterator[BrowserWatch | None]:
        with watch_session(self.client, enabled=self.watch_enabled,
                           shot_dir=self.watch_dir) as watcher:
            yield watcher

    def profile(self):
        password = credentials.get_password()
        if not password:
            raise RuntimeError("no stored password -- run login first")
        html = session.unlock_profile(self.client, password)
        info = session.parse_profile(html)
        resume = session.fetch_resume(self.client, info.profile_url)
        self.save()
        return info, resume

    def levels(self):
        return problems.list_levels(self.client)
    def categories(self, level: int):
        return problems.list_categories(self.client, level)
    def tracks(self, level: int, category: int):
        return problems.list_tracks(self.client, level, category)
    def sets(self, level: int, category: int, track: int):
        return problems.list_sets(self.client, level, category, track)

    def problems_list(self, level: int, category: int, track: int, set_index: int, *, page=None):
        return problems.list_problems(self.client, level, category, track, set_index, page=page)

    def problem(self, level: int, category: int, track: int, set_index: int, *, problem_index=None, program_id=None):
        return problems.get_problem_detail(self.client, level, category, track, set_index,
                                           problem_index=problem_index, program_id=program_id)

    def completed_units(self, category: int, track: int, chapter: int):
        return harvest_completed(self.client, category, track, chapter)

    def crawl(self, levels: list[int], **kwargs):
        return problems.crawl_catalogue(self.client, levels, **kwargs)

    def solved(self, kind: str = "tracks"):
        return fetch_solved(self.client, kind)

    def leaderboard(self, board: str = "code", *, page: int | None = 0):
        return leaderboards.fetch_board(self.client, board, page=page)

    def mcq_reports(self):
        return stats.fetch_mcq_list(self.client)

    def mcq_detail(self, row_index: int):
        return stats.fetch_mcq_detail(self.client, row_index)
    def code_reports(self):
        return stats.fetch_code_reports(self.client)
    def code_summary(self, row_index: int):
        return stats.fetch_code_summary(self.client, row_index)
    def score_analysis(self):
        return stats.score.fetch_score_analysis(self.client)

    def time_questions(self, mins="1", secs="30", recent="25"):
        return stats.score.fetch_time_questions(self.client, mins=mins, secs=secs, recent=recent)

    def _mirror(self, watcher, **kwargs) -> None:
        from .site_mirror import mirror_after  # noqa: PLC0415
        mirror_after(self, watcher, **kwargs)

    def mirror(self, watcher, level: int, category: int, track: int, set_index: int, *, problem_index=None, program_id=None, final_button_id: str | None = None) -> None:
        """Drill the watch browser to a problem. Resolve the button first."""
        self._mirror(watcher, level=level, category=category, track=track,
                     set_index=set_index, problem_index=problem_index,
                     program_id=program_id, editor=True,
                     final_button_id=final_button_id)

    def problem_button(self, level: int, category: int, track: int, set_index: int, *, problem_index=None, program_id=None) -> str:
        """Button id for a problem; resolve BEFORE a solving run removes it."""
        from .site_mirror import final_button  # noqa: PLC0415
        return final_button(self.client, level=level, category=category,
                            track=track, set_index=set_index,
                            problem_index=problem_index, program_id=program_id)

    def show_submitted(self, watcher, *, code: str | None = None, blanks: list[str] | None = None) -> None:
        """Display submitted code/blanks in the watch browser's editor."""
        from .site_mirror import show_submitted  # noqa: PLC0415
        show_submitted(self, watcher, code=code, blanks=blanks)

    def open_problem(self, level: int, category: int, track: int, set_index: int, *, problem_index=None, program_id=None, captcha_answer=None, captcha_prompt=None, captcha_out=None, captcha_dir=None, watcher=None):
        editor = solver.open_editor(
            self.client, level, category, track, set_index,
            problem_index=problem_index, program_id=program_id,
            captcha_answer=captcha_answer, captcha_prompt=captcha_prompt,
            captcha_out=captcha_out, captcha_dir=captcha_dir)
        self._mirror(watcher, level=level, category=category, track=track,
                     set_index=set_index, problem_index=problem_index,
                     program_id=program_id, editor=True)
        return editor
    def solve_problem(self, level: int, category: int, track: int, set_index: int, *, problem_index=None, program_id=None, code=None, blanks=None, custom=None, captcha_answer=None, captcha_prompt=None, captcha_out=None, captcha_dir=None, watcher=None):
        """Open + run (marks solved). ``CaptchaRequired`` carries the PNG path."""
        final = None
        if watcher is not None:
            try: final = self.problem_button(level, category, track, set_index, problem_index=problem_index, program_id=program_id)
            except Exception: pass  # mirror() re-resolves pre-run (and warns)
        self.mirror(watcher, level, category, track, set_index, problem_index=problem_index, program_id=program_id, final_button_id=final)
        editor = solver.open_editor(
            self.client, level, category, track, set_index,
            problem_index=problem_index, program_id=program_id,
            captcha_answer=captcha_answer, captcha_prompt=captcha_prompt, captcha_out=captcha_out, captcha_dir=captcha_dir)
        result = solver.run_solution(self.client, editor, code=code, blanks=blanks, custom=custom)
        self.show_submitted(watcher, code=code, blanks=blanks)
        self.save()
        return result

    def solution(self, level: int, category: int, track: int, set_index: int, *, problem_index=None, program_id=None, lang=None, captcha_answer=None, captcha_prompt=None, captcha_out=None, captcha_dir=None, watcher=None) -> dict[str, str]:
        """View Solution code by language (opens editor; saves/runs nothing)."""
        from .site_solution import fetch_solution  # noqa: PLC0415
        return fetch_solution(self, watcher, level, category, track, set_index, problem_index=problem_index, program_id=program_id, lang=lang, captcha_answer=captcha_answer, captcha_prompt=captcha_prompt, captcha_out=captcha_out, captcha_dir=captcha_dir)
