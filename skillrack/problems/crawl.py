"""Catalogue crawler (eiga-cli pattern, synchronous JSF adaptation):
in-order walk, ProgramID dedupe, caps, progress callback, partial-
failure tolerance. ``complete`` is False unless every branch succeeded
and no cap truncated the walk.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime

import httpx

from .crawl_walk import crawl_level


@dataclass
class CrawlResult:
    data: dict
    failures: list[str] = field(default_factory=list)
    complete: bool = True
    duplicates_skipped: int = 0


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

    def progress(self, message: str) -> None:
        if self.on_progress:
            self.on_progress(message)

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


def crawl_catalogue(
    client: httpx.Client,
    levels: list[int],
    *,
    max_sets: int | None = None,
    max_problems: int | None = None,
    on_progress: Callable[[str], None] | None = None,
) -> CrawlResult:
    state = _CrawlState(
        max_sets=max_sets,
        max_problems=max_problems,
        on_progress=on_progress,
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
