"""Catalogue crawler (eiga-cli pattern, synchronous JSF adaptation):
in-order walk, ProgramID dedupe, caps, progress callback, partial-
failure tolerance. ``complete`` is False unless every branch succeeded
and no cap truncated the walk.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone

import httpx

from ..session import AuthError
from .api import list_all_problems
from .models import ProblemsError
from .nav import category_html, set_page_html, track_page_html
from .parsers_lists import parse_categories, parse_sets, parse_tracks


@dataclass
class CrawlResult:
    data: dict
    failures: list[str] = field(default_factory=list)
    complete: bool = True
    duplicates_skipped: int = 0


def _problem_row(problem) -> dict:
    return {
        "program_id": problem.program_id,
        "title": problem.title,
        "solved_by": problem.solved_by,
    }


def crawl_catalogue(
    client: httpx.Client,
    levels: list[int],
    *,
    max_sets: int | None = None,
    max_problems: int | None = None,
    on_progress: Callable[[str], None] | None = None,
) -> CrawlResult:
    failures: list[str] = []
    seen_problems: set[int | None] = set()
    duplicates = 0
    sets_done = 0
    problems_done = 0
    truncated = False

    def progress(message: str) -> None:
        if on_progress:
            on_progress(message)

    def capped() -> bool:
        return (max_sets is not None and sets_done >= max_sets) or (
            max_problems is not None and problems_done >= max_problems
        )

    catalogue: dict = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "levels": [],
    }

    for level in levels:
        if capped():
            truncated = True
            break
        progress(f"level {level}")
        try:
            categories = parse_categories(category_html(client, level))
        except (ProblemsError, AuthError, httpx.HTTPError) as exc:
            failures.append(f"level {level}: {exc}")
            continue
        level_row: dict = {"level": level, "categories": []}
        catalogue["levels"].append(level_row)
        for category in categories:
            if capped():
                truncated = True
                break
            progress(f"level {level} category {category.title}")
            try:
                tracks = parse_tracks(
                    track_page_html(client, level, category.index)
                )
            except (ProblemsError, AuthError, httpx.HTTPError) as exc:
                failures.append(f"level {level}/{category.title}: {exc}")
                continue
            cat_row: dict = {
                "title": category.title,
                "label": category.label,
                "tracks": [],
            }
            level_row["categories"].append(cat_row)
            for track in tracks:
                if capped():
                    truncated = True
                    break
                progress(f"track {track.title}")
                try:
                    sets = parse_sets(
                        set_page_html(client, level, category.index, track.index)
                    )
                except (ProblemsError, AuthError, httpx.HTTPError) as exc:
                    failures.append(f"track {track.title}: {exc}")
                    continue
                track_row: dict = {"title": track.title, "sets": []}
                cat_row["tracks"].append(track_row)
                for program_set in sets:
                    if capped():
                        truncated = True
                        break
                    progress(f"set {program_set.title}")
                    try:
                        items = list_all_problems(
                            client, level, category.index, track.index,
                            program_set.index,
                        )
                    except (ProblemsError, AuthError, httpx.HTTPError) as exc:
                        failures.append(f"set {program_set.title}: {exc}")
                        continue
                    rows = []
                    for problem in items:
                        if problem.program_id in seen_problems:
                            duplicates += 1
                            continue
                        seen_problems.add(problem.program_id)
                        rows.append(_problem_row(problem))
                    problems_done += len(rows)
                    sets_done += 1
                    track_row["sets"].append(
                        {
                            "title": program_set.title,
                            "language": program_set.language,
                            "challenges_count": program_set.challenges_count,
                            "problems": rows,
                        }
                    )

    complete = not failures and not truncated
    return CrawlResult(
        data=catalogue,
        failures=failures,
        complete=complete,
        duplicates_skipped=duplicates,
    )
