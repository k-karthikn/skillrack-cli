"""Library facade: one Skillrack client over session/problems/solver/stats.

    site = Skillrack(); site.ensure()
    result = site.solve_problem(2, 0, 0, 0, program_id=9862, blanks=[...])

Mirror/solver actions live in ``site_actions.ActionMethods``; this module
keeps the client, session and read-only browsing/report methods.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import httpx

from . import (
    codetests,
    credentials,
    daily,
    leaderboards,
    mcqtests,
    medals,
    problems,
    scheduled,
    session,
    solver,
    stats,
)
from .problems.learn_harvest import harvest_completed
from .problems.solved import fetch_solved
from .site_actions import ActionMethods
from .watch import BrowserWatch, watch_session


class Skillrack(ActionMethods):
    def __init__(
        self,
        client: httpx.Client | None = None,
        *,
        watch: bool = False,
        watch_dir: str | Path = "watch-shots",
    ) -> None:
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
        with watch_session(
            self.client, enabled=self.watch_enabled, shot_dir=self.watch_dir
        ) as watcher:
            yield watcher

    def profile(self):
        password = credentials.get_password()
        if not password:
            raise RuntimeError("no stored password -- run login first")
        info, resume = session.load_profile(self.client, password)
        self.save()
        return info, resume

    def change_password(self, new_password: str) -> str:
        password = credentials.get_password()
        if not password:
            raise RuntimeError("no stored password -- run login first")
        message = session.change_password(self.client, password, new_password)
        self.save()
        account = self._account
        try:
            credentials.update_password(
                new_password,
                login_id=account.login_id if account else None,
            )
        except (
            credentials.CredentialStoreError,
            credentials.KeyringUnavailable,
            OSError,
        ) as exc:
            raise RuntimeError(
                "password changed on the site, but the stored password was "
                f"not updated: {exc}"
            ) from exc
        return message

    # -- read-only browsing and reports --

    def levels(self):
        return problems.list_levels(self.client)

    def categories(self, level: int):
        return problems.list_categories(self.client, level)

    def tracks(self, level: int, category: int):
        return problems.list_tracks(self.client, level, category)

    def sets(self, level: int, category: int, track: int):
        return problems.list_sets(self.client, level, category, track)

    def problems_list(
        self, level: int, category: int, track: int, set_index: int, *, page=None
    ):
        return problems.list_problems_cached(
            self.client, level, category, track, set_index, page=page
        )

    def problem(
        self,
        level: int,
        category: int,
        track: int,
        set_index: int,
        *,
        problem_index=None,
        program_id=None,
    ):
        return problems.get_problem_detail(
            self.client,
            level,
            category,
            track,
            set_index,
            problem_index=problem_index,
            program_id=program_id,
        )

    def completed_units(self, category: int, track: int, chapter: int):
        return harvest_completed(self.client, category, track, chapter)

    def crawl(self, levels: list[int], **kwargs):
        return problems.crawl_catalogue(self.client, levels, **kwargs)

    def solved(self, kind: str = "tracks"):
        return fetch_solved(self.client, kind)

    def leaderboard(
        self, board: str = "code", *, page: int | None = 0, ranking: str = "all"
    ):
        return leaderboards.fetch_board(self.client, board, page=page, ranking=ranking)

    # -- Daily Challenge / Daily Test (httpx only; never mirrored) --

    def daily(self, kind: str = "DC"):
        return daily.get_daily(self.client, kind)

    def open_daily(
        self,
        kind: str = "DC",
        *,
        captcha_answer=None,
        captcha_prompt=None,
        captcha_out=None,
        captcha_dir=None,
    ):
        """Open the daily editor (captcha gate only; saves/runs nothing)."""
        editor = daily.open_daily(
            self.client,
            kind,
            captcha_answer=captcha_answer,
            captcha_prompt=captcha_prompt,
            captcha_out=captcha_out,
            captcha_dir=captcha_dir,
        )
        self.save()
        return editor

    def solve_daily(
        self,
        kind: str = "DC",
        *,
        code=None,
        custom=None,
        captcha_answer=None,
        captcha_prompt=None,
        captcha_out=None,
        captcha_dir=None,
    ):
        """Open + Save/Run (a real run submits today's attempt)."""
        editor = self.open_daily(
            kind,
            captcha_answer=captcha_answer,
            captcha_prompt=captcha_prompt,
            captcha_out=captcha_out,
            captcha_dir=captcha_dir,
        )
        result = solver.run_solution(self.client, editor, code=code, custom=custom)
        self.save()
        return result

    # -- Scheduled code tests (httpx only; real Run submits each challenge) --

    def scheduled_code_tests(self):
        return codetests.list_scheduled(self.client)

    def solve_scheduled_code_test(self, *, index=None, ref_id=None, **kwargs):
        """Solve an already-scheduled code test (state-changing)."""
        outcomes = codetests.solve_test(
            self.client, index=index, ref_id=ref_id, **kwargs
        )
        self.save()
        return outcomes

    def mcq_catalogue(self, category: str = "f", *, page: int | None = None):
        return mcqtests.fetch_catalogue(self.client, category, page=page)

    def scheduled_mcq_tests(self):
        return scheduled.list_scheduled(self.client, mcqtests.McqTestError)

    def take_scheduled_mcq(self, *, index=None, ref_id=None):
        """Open a scheduled MCQ test's instructions (does not start it)."""
        info, html = mcqtests.take_mcq_test(self.client, index=index, ref_id=ref_id)
        self.save()
        return info, html

    def medals(self, **kwargs):
        return medals.fetch_medals(self.client, **kwargs)

    def mcq_reports(self):
        return stats.fetch_mcq_list(self.client)

    def mcq_detail(self, row_index: int):
        return stats.fetch_mcq_detail(self.client, row_index)

    def code_reports(self, with_summaries: bool = False):
        return stats.fetch_code_reports(self.client, with_summaries=with_summaries)

    def code_summary(self, row_index: int):
        return stats.fetch_code_summary(self.client, row_index)

    def score_analysis(self):
        return stats.score.fetch_score_analysis(self.client)

    def time_questions(self, mins="1", secs="30", recent="25"):
        return stats.score.fetch_time_questions(
            self.client, mins=mins, secs=secs, recent=recent
        )
