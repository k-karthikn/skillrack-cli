"""Catalogue crawler (eiga-cli pattern, synchronous JSF adaptation):
in-order walk, ProgramID dedupe, caps, progress callback, partial-
failure tolerance. ``complete`` is False unless every branch succeeded
and no cap truncated the walk. Sets inside a track may be fetched in
small parallel batches (``workers``; see ``crawl_sets``).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime

import httpx

from .crawl_walk import crawl_level
from .models import Problem, ProblemsError, ProgramSet

DEFAULT_WORKERS = 4


@dataclass
class CrawlResult:
    data: dict
    failures: list[str] = field(default_factory=list)
    complete: bool = True
    duplicates_skipped: int = 0


def _problem_row(problem: Problem) -> dict:
    return {
        "program_id": problem.program_id,
        "title": problem.title,
        "solved_by": problem.solved_by,
    }


@dataclass
class _CrawlState:
    failures: list[str] = field(default_factory=list)
    seen_problems: set[int | None] = field(default_factory=set)
    duplicates: int = 0
    sets_done: int = 0
    problems_done: int = 0
    truncated: bool = False
    max_sets: int | None = None
    max_problems: int | None = None
    on_progress: Callable[[str], None] | None = None
    workers: int = 1

    def progress(self, message: str) -> None:
        if self.on_progress:
            self.on_progress(message)

    def remaining_sets(self) -> int | None:
        if self.max_sets is None:
            return None
        return max(0, self.max_sets - self.sets_done)

    def check_cap(self) -> bool:
        capped = (
            self.max_sets is not None and self.sets_done >= self.max_sets
        ) or (
            self.max_problems is not None
            and self.problems_done >= self.max_problems
        )
        if capped:
            self.truncated = True
        return capped

    def apply_set(
        self,
        track_row: dict,
        program_set: ProgramSet,
        items: list[Problem],
        error: Exception | None,
    ) -> None:
        """Record one fetched set (or its failure) in walk order."""
        if error is not None:
            self.failures.append(f"set {program_set.title}: {error}")
            return
        rows = []
        for problem in items:
            if problem.program_id in self.seen_problems:
                self.duplicates += 1
                continue
            self.seen_problems.add(problem.program_id)
            rows.append(_problem_row(problem))
        self.problems_done += len(rows)
        self.sets_done += 1
        track_row["sets"].append(
            {
                "title": program_set.title,
                "language": program_set.language,
                "challenges_count": program_set.challenges_count,
                "problems": rows,
            }
        )


def crawl_catalogue(
    client: httpx.Client,
    levels: list[int],
    *,
    max_sets: int | None = None,
    max_problems: int | None = None,
    on_progress: Callable[[str], None] | None = None,
    workers: int = DEFAULT_WORKERS,
) -> CrawlResult:
    if workers < 1:
        raise ProblemsError(f"workers must be >= 1 (got {workers})")
    state = _CrawlState(
        max_sets=max_sets,
        max_problems=max_problems,
        on_progress=on_progress,
        workers=workers,
    )
    catalogue: dict = {
        "generated_at": datetime.now(UTC).isoformat(),
        "levels": [],
    }
    for level in levels:
        if state.check_cap():
            break
        crawl_level(state, client, level, catalogue)
    complete = not state.failures and not state.truncated
    return CrawlResult(
        data=catalogue,
        failures=state.failures,
        complete=complete,
        duplicates_skipped=state.duplicates,
    )
