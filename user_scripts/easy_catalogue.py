"""Read-only helpers for the Level-N easy-problem picker (see solve_easy_*.py).

Catalogue reads reuse `problems crawl`'s 15-min cache; nothing here mutates
site state. Selection is "most solved by other users first", which tracks the
gentle problems well. Solutions are keyed by ProgramID:

    <pid>.c        free editor  -> whole source
    <pid>.blanks   multifib     -> JSON array of strings, one per blank
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from skillrack_cli import Skillrack, problems
from skillrack_cli.config import config_dir
from skillrack_cli.problems.cache import CatalogueCache

DEFAULT_SOLUTIONS = Path.home() / "Projects" / "skillrack-solutions" / "solutions"


def load_level(site: Skillrack, level: int, refresh: bool) -> dict:
    """Cached catalogue walk (shares `problems crawl`'s cache key)."""
    key = f"catalogue:levels={level}:sets=None:problems=None"
    cache = CatalogueCache(config_dir() / "cache")
    data = None if refresh else cache.load(key)
    if data is None:
        print(f"crawling level {level} (takes a few minutes; cached 15 min) ...",
              file=sys.stderr)
        crawled = problems.crawl_catalogue(
            site.client, [level],
            on_progress=lambda msg: print(f"  {msg}", file=sys.stderr))
        data = crawled.data
        if crawled.complete:
            cache.save(key, data)
        else:
            print(f"crawl incomplete ({len(crawled.failures)} failures)",
                  file=sys.stderr)
    for row in data.get("levels", []):
        if row.get("level") == level:
            return row
    raise SystemExit(f"level {level} not present in catalogue")


def walk(level_row: dict):
    """Yield one candidate per listed (unsolved) problem, with coordinates."""
    for ci, category in enumerate(level_row.get("categories", [])):
        for ti, track in enumerate(category.get("tracks", [])):
            for si, pset in enumerate(track.get("sets", [])):
                for item in pset.get("problems", []):
                    if item.get("program_id") is None:
                        continue
                    yield {
                        "program_id": int(item["program_id"]),
                        "title": item.get("title") or "",
                        "solved_by": item.get("solved_by") or 0,
                        "category": ci,
                        "track": ti,
                        "set_index": si,
                    }


def payload_for(pid: int, directory: Path):
    """(code, blanks) from the solutions dir, or None when neither file exists."""
    blanks = directory / f"{pid}.blanks"
    if blanks.exists():
        return None, json.loads(blanks.read_text(encoding="utf-8"))
    code = directory / f"{pid}.c"
    if code.exists():
        return code.read_text(encoding="utf-8"), None
    return None


def read_payload(path: Path):
    """(code, blanks) from an explicit .c or .blanks path."""
    text = path.read_text(encoding="utf-8")
    return (None, json.loads(text)) if path.suffix == ".blanks" else (text, None)


def show(rows: list[dict], directory: Path) -> None:
    print(f"{'#':>2}  {'pid':>6}  {'solved':>7}  ready  title")
    for number, row in enumerate(rows, 1):
        ready = "yes" if payload_for(row["program_id"], directory) else "no"
        print(f"{number:>2}  {row['program_id']:>6}  {row['solved_by']:>7}"
              f"  {ready:>5}  {row['title'][:58]}")
