"""Per-branch problem-list cache (short TTL, invalidated on solve).

``list_problems`` across pages costs a full drill-down plus one paging
post per page; repeating the same branch repaid every request (lab
audit 2026-12-21). Full-list results (not single-page requests or
Level-1 lesson rows) are cached by branch key under the config cache
dir. A successful real Run marks a problem solved and shrinks the list,
so ``solver.run`` clears this cache; entries also expire on a short TTL.
"""

from __future__ import annotations

import os
from pathlib import Path

import httpx

from ..config import config_dir
from .cache import CatalogueCache
from .models import Problem

LIST_TTL_SECONDS = 5 * 60


def _cache() -> CatalogueCache:
    return CatalogueCache(
        config_dir() / "cache" / "lists", ttl_seconds=LIST_TTL_SECONDS
    )


def _key(level: int, category: int, track: int, set_index: int) -> str:
    return (
        f"problems:level={level}:category={category}:"
        f"track={track}:set={set_index}"
    )


def _encode(items: list[Problem]) -> list[dict]:
    return [
        {
            "index": item.index,
            "title": item.title,
            "program_id": item.program_id,
            "solved_by": item.solved_by,
            "button_id": item.button_id,
        }
        for item in items
    ]


def _decode(data: object) -> list[Problem] | None:
    if not isinstance(data, list):
        return None
    items: list[Problem] = []
    try:
        for row in data:
            if not isinstance(row, dict):
                return None
            items.append(
                Problem(
                    index=int(row["index"]),
                    title=str(row["title"]),
                    program_id=(
                        None if row["program_id"] is None
                        else int(row["program_id"])
                    ),
                    solved_by=(
                        None if row["solved_by"] is None
                        else int(row["solved_by"])
                    ),
                    button_id=str(row["button_id"]),
                )
            )
    except (KeyError, TypeError, ValueError):
        return None
    return items


def load_cached_problem_list(
    level: int, category: int, track: int, set_index: int
) -> list[Problem] | None:
    return _decode(_cache().load(_key(level, category, track, set_index)))


def save_cached_problem_list(
    level: int, category: int, track: int, set_index: int,
    items: list[Problem],
) -> None:
    if items:
        _cache().save(_key(level, category, track, set_index), _encode(items))


def clear_problem_list_cache() -> None:
    """Best-effort invalidation after a successful real solve."""
    directory: Path = config_dir() / "cache" / "lists"
    try:
        names = os.listdir(directory)
    except OSError:
        return
    for name in names:
        if name.endswith(".json"):
            try:
                (directory / name).unlink()
            except OSError:
                pass


def list_problems_cached(
    client: httpx.Client,
    level: int,
    category_index: int,
    track_index: int,
    set_index: int,
    page: int | None = None,
) -> list[Problem]:
    """Cached full-list lookup for display flows; bypass for page/lessons."""
    from .api import list_problems

    if page is not None or level == 1:
        return list_problems(
            client, level, category_index, track_index, set_index, page=page
        )
    cached = load_cached_problem_list(
        level, category_index, track_index, set_index
    )
    if cached is not None:
        return cached
    items = list_problems(
        client, level, category_index, track_index, set_index
    )
    save_cached_problem_list(
        level, category_index, track_index, set_index, items
    )
    return items
