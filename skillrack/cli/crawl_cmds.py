"""problems crawl command: full catalogue JSON dump (eiga-style)."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

from .. import problems
from ..config import config_dir
from ..problems.cache import CatalogueCache
from .context import fail, guarded

ALL_LEVELS = [2, 3, 4, 5, 6]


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


def _load_catalogue(
    args: argparse.Namespace, levels: list[int], key: str, cache: CatalogueCache
) -> tuple[problems.CrawlResult | None, int]:
    if not args.force:
        cached = cache.load(key)
        if cached is not None:
            print(f"using cached catalogue for levels {levels}", file=sys.stderr)
            return problems.CrawlResult(data=cached, complete=True), 0
    result, code = guarded(
        lambda c: problems.crawl_catalogue(
            c,
            levels,
            max_sets=args.max_sets,
            max_problems=args.max_problems,
            on_progress=lambda msg: print(f"  {msg} ...", file=sys.stderr),
            workers=args.workers,
        ),
        (problems.ProblemsError,),
    )
    if code:
        return None, code
    if result.complete:
        cache.save(key, result.data)
    return result, 0


def _count_rows(data: dict) -> dict[str, int]:
    counts = {"categories": 0, "tracks": 0, "sets": 0, "problems": 0}
    for level_row in data.get("levels", []):
        for cat in level_row.get("categories", []):
            counts["categories"] += 1
            for track in cat.get("tracks", []):
                counts["tracks"] += 1
                for program_set in track.get("sets", []):
                    counts["sets"] += 1
                    counts["problems"] += len(program_set.get("problems", []))
    return counts


def _report(
    result: problems.CrawlResult, counts: dict[str, int], out: Path
) -> int:
    print(
        f"crawl {'complete' if result.complete else 'PARTIAL'}: "
        f"{counts['categories']} categories, {counts['tracks']} tracks, "
        f"{counts['sets']} sets, {counts['problems']} problems "
        f"({result.duplicates_skipped} duplicates skipped) -> {out}"
    )
    for failure in result.failures:
        print(f"  FAILED {failure}", file=sys.stderr)
    return 0 if result.complete else 1


def cmd_problems_crawl(args: argparse.Namespace) -> int:
    levels = args.level or ALL_LEVELS
    key = _cache_key(levels, args.max_sets, args.max_problems)
    cache = CatalogueCache(config_dir() / "cache")
    result, code = _load_catalogue(args, levels, key, cache)
    if result is None:
        return code
    out = Path(args.out)
    try:
        _write_json_atomic(out, result.data)
    except OSError as exc:
        return fail(f"cannot write {out}: {exc}")
    return _report(result, _count_rows(result.data), out)
