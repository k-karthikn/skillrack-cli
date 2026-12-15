"""Read-only helpers for the Level-N easy-problem picker (see solve_easy_*.py).

Catalogue reads reuse `problems crawl`'s 15-min cache; nothing here mutates
site state. Selection is "most solved by other users first", which tracks the
gentle problems well.

Payloads are keyed by ProgramID in the solutions dir, extension-first:

    <pid>.blanks   multifib  -> JSON array of strings, one per blank
    <pid>.py       free      -> Python source (Level 2 is mostly Python)
    <pid>.c        free      -> C source
    <pid>.cpp      free      -> C++ source
    <pid>.java     free      -> Java source

For free editors the submission language is resolved from the extension
against the editor's own language list, so the site gets a matching value.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from skillrack_cli import Skillrack, problems
from skillrack_cli.config import config_dir
from skillrack_cli.problems.cache import CatalogueCache

DEFAULT_SOLUTIONS = Path.home() / "Projects" / "skillrack-solutions" / "solutions"
SUFFIXES = (".blanks", ".py", ".c", ".cpp", ".java")
LANG_TOKENS = {
    ".py": ("python", "py"),
    ".c": ("c",),
    ".cpp": ("cpp", "c++", "cpp23"),
    ".java": ("java",),
}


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


def payload_path(pid: int, directory: Path) -> Path | None:
    """First existing `<pid>.<ext>` in SUFFIXES order, or None."""
    for suffix in SUFFIXES:
        candidate = directory / f"{pid}{suffix}"
        if candidate.exists():
            return candidate
    return None


def payload_of(path: Path):
    """(code, blanks) for a payload path; blanks only for `.blanks`."""
    text = path.read_text(encoding="utf-8")
    return (None, json.loads(text)) if path.suffix == ".blanks" else (text, None)


def _label_matches(label: str, token: str) -> bool:
    """Token match that tolerates version suffixes ("Python3", "cpp23")."""
    label = label.strip().lower()
    if not label.startswith(token):
        return False
    rest = label[len(token):]
    return not rest or not rest[0].isalpha()


def resolve_language(editor, path: Path) -> str | None:
    """Editor language value matching the payload extension, or None."""
    tokens = LANG_TOKENS.get(path.suffix)
    if not tokens:
        return None
    for token in tokens:
        for language in editor.languages:
            if _label_matches(language.label, token):
                return language.value
    return None


def show(rows: list[dict], directory: Path) -> None:
    print(f"{'#':>2}  {'pid':>6}  {'solved':>7}  payload  title")
    for number, row in enumerate(rows, 1):
        path = payload_path(row["program_id"], directory)
        ready = path.suffix.lstrip(".") if path else "none"
        print(f"{number:>2}  {row['program_id']:>6}  {row['solved_by']:>7}"
              f"  {ready:>7}  {row['title'][:56]}")
