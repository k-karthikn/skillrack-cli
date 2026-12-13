"""problems crawl command: full catalogue JSON dump (eiga-style)."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

import httpx

from .. import problems, session
from ..config import config_dir
from ..problems.cache import CatalogueCache
from .context import fail, require_client

ALL_LEVELS = [2, 3, 4, 5, 6, 100]


def _write_json_atomic(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=str(path.parent), delete=False
    ) as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False)
        temporary = Path(stream.name)
    temporary.replace(path)


def _cache_key(levels: list[int], max_sets, max_problems) -> str:
    return f"catalogue:levels={','.join(map(str, levels))}:sets={max_sets}:problems={max_problems}"


def cmd_problems_crawl(args: argparse.Namespace) -> int:
    client = require_client()
    if client is None:
        return fail("not logged in -- run 'login' first")
    levels = args.level or ALL_LEVELS
    key = _cache_key(levels, args.max_sets, args.max_problems)
    cache = CatalogueCache(config_dir() / "cache")

    result = None
    if not args.force:
        cached = cache.load(key)
        if cached is not None:
            print(f"using cached catalogue for levels {levels}", file=sys.stderr)
            result = problems.CrawlResult(data=cached, complete=True)

    if result is None:
        try:
            result = problems.crawl_catalogue(
                client,
                levels,
                max_sets=args.max_sets,
                max_problems=args.max_problems,
                on_progress=lambda msg: print(f"  {msg} ...", file=sys.stderr),
            )
        except httpx.HTTPError as exc:
            return fail(f"network error: {exc}")
        except (problems.ProblemsError, session.AuthError) as exc:
            return fail(str(exc))
        if result.complete:
            cache.save(key, result.data)

    session.save_cookies(client)
    out = Path(args.out)
    try:
        _write_json_atomic(out, result.data)
    except OSError as exc:
        return fail(f"cannot write {out}: {exc}")

    counts = {"categories": 0, "tracks": 0, "sets": 0, "problems": 0}
    for level_row in result.data.get("levels", []):
        for cat in level_row.get("categories", []):
            counts["categories"] += 1
            for track in cat.get("tracks", []):
                counts["tracks"] += 1
                for program_set in track.get("sets", []):
                    counts["sets"] += 1
                    counts["problems"] += len(program_set.get("problems", []))
    print(
        f"crawl {'complete' if result.complete else 'PARTIAL'}: "
        f"{counts['categories']} categories, {counts['tracks']} tracks, "
        f"{counts['sets']} sets, {counts['problems']} problems "
        f"({result.duplicates_skipped} duplicates skipped) -> {out}"
    )
    for failure in result.failures:
        print(f"  FAILED {failure}", file=sys.stderr)
    return 0 if result.complete else 1
