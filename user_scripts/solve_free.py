#!/usr/bin/env python3
"""Solve every recorded free-code (Ace/txtCode) problem still listed as unsolved.

Candidates come from the harvested statements: `shape: "free"` with a payload
next to it (`<pid>.py|.c|.cpp|.java`), levels 2-6, statuses
`unsolved-authored` (L3-L6) and `site-viewed` (L2). The account's live list
is read first so already-solved problems are skipped without opening them.

For each problem the editor is opened (captcha), then the payload for the
editor's *currently selected language* is chosen (fallback: any payload);
`easy_formats.compose` decides how to submit it against the editor's prefilled
text. A real Run marks the problem solved permanently.

    uv run python user_scripts/solve_free.py --plan
    uv run python user_scripts/solve_free.py --yes --count 100
"""

from __future__ import annotations

import argparse
import collections
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from skillrack import Skillrack, problems, solver  # noqa: E402

try:  # run as a script (user_scripts/ on sys.path)
    from easy_catalogue import LANG_TOKENS, payload_of, resolve_language
    from easy_formats import FormatRefused, compose
except ImportError:  # imported as a module
    from user_scripts.easy_catalogue import LANG_TOKENS, payload_of, resolve_language
    from user_scripts.easy_formats import FormatRefused, compose

DEFAULT_ROOT = Path("~/Projects/skillrack-solutions").expanduser()
DEFAULT_CATALOGUE = Path(__file__).with_name("live_catalogue.json")
KEYS = ("program_id", "title", "level", "category_index", "track_index",
        "set_index", "shape", "status")
STATUSES = ("unsolved-authored", "site-viewed")
EXTS = (".py", ".c", ".cpp", ".java")


def front_matter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    meta: dict[str, str] = {}
    for line in text[3:end].splitlines() if end > 0 else ():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        if key.strip() in KEYS:
            meta[key.strip()] = value.strip().strip('"')
    return meta


def has_payload(pid: int, directory: Path) -> bool:
    return any((directory / f"{pid}{ext}").exists() for ext in EXTS)


def candidates(root: Path) -> list[dict]:
    rows: list[dict] = []
    for stmt in sorted((root / "statements").glob("*.md")):
        meta = front_matter(stmt)
        if meta.get("shape") != "free" or meta.get("status") not in STATUSES:
            continue
        level = int(meta.get("level", 0))
        if level < 2:
            continue  # level-1 tutorial units use the chapter/captcha flow
        pid = int(meta["program_id"])
        if not has_payload(pid, root / "solutions"):
            continue
        rows.append({
            "program_id": pid,
            "title": meta.get("title") or stmt.stem,
            "level": level,
            "category": int(meta["category_index"]),
            "track": int(meta["track_index"]),
            "set_index": int(meta["set_index"]),
        })
    return rows


def live_unsolved(site: Skillrack, rows: list[dict]) -> list[dict]:
    """Keep only rows present in this account's live (unsolved) list."""
    groups: dict[tuple[int, int, int, int], list[dict]] = collections.defaultdict(list)
    for row in rows:
        groups[(row["level"], row["category"], row["track"], row["set_index"])].append(row)
    out: list[dict] = []
    for key, grp in sorted(groups.items()):
        listed: set[int | None] = set()
        for attempt in range(2):
            try:
                listed = {p.program_id for p in problems.list_all_problems(site.client, *key)}
                break
            except Exception as exc:  # noqa: BLE001 - retry once, then skip set
                print(f"set {key} listing failed: {exc}", file=sys.stderr)
                if attempt:
                    break
                time.sleep(2)
        out.extend(r for r in grp if r["program_id"] in listed)
    return out


def _label_matches(label: str, token: str) -> bool:
    low = label.strip().lower()
    if not low.startswith(token):
        return False
    rest = low[len(token):]
    return not rest or not rest[0].isalpha()


def pick_payload(pid: int, directory: Path, label: str) -> Path | None:
    """Payload for the editor's selected language first, then any available."""
    matched = [
        ext for ext in EXTS
        if any(_label_matches(label, t) for t in LANG_TOKENS.get(ext, ()))
    ]
    for ext in matched + [e for e in EXTS if e not in matched]:
        candidate = directory / f"{pid}{ext}"
        if candidate.exists():
            return candidate
    return None


def solve_row(site: Skillrack, row: dict, root: Path,
              run_timeout: float = 45.0) -> str:
    pid = row["program_id"]
    try:
        editor = solver.open_editor(
            site.client, row["level"], row["category"], row["track"],
            row["set_index"], program_id=pid)
    except solver.CaptchaRequired as exc:
        print(f"captcha decode failed (image {exc.image_path}) -- skipped")
        return "skipped"
    except (solver.SolverError, problems.ProblemsError) as exc:
        print(f"cannot open editor: {exc}")
        return "failed"
    if editor.kind != "free":
        print(f"editor is {editor.kind}, not free code -- skipped")
        return "skipped"
    labels = {lang.value: lang.label for lang in editor.languages}
    label = labels.get(editor.selected_language, "")
    path = pick_payload(pid, root / "solutions", label)
    if path is None:
        print("no payload for this editor -- skipped")
        return "skipped"
    code, _ = payload_of(path)
    try:
        code, action = compose(editor.initial_code, code, allow_replace=False)
    except FormatRefused as exc:
        print(f"format refused: {exc} -- skipped")
        return "skipped"
    language = resolve_language(editor, path) or editor.selected_language
    print(f"  [{path.suffix} -> {language}] {action}")
    try:
        result = solver.run_solution(site.client, editor, code=code,
                                     language=language, timeout_s=run_timeout,
                                     poll_interval_s=2.0)
    except (solver.SolverError, problems.ProblemsError) as exc:
        print(f"run failed: {exc}")
        return "failed"
    site.save()
    print((result.text or "(no result text)").strip()[:600])
    return "solved" if result.success else "failed"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--plan", action="store_true", help="list candidates only")
    ap.add_argument("--yes", action="store_true", help="skip the confirmation")
    ap.add_argument("--count", type=int, default=0, help="solve at most N (0=all)")
    ap.add_argument("--delay-min", type=float, default=0.0,
                    help="min think delay seconds (default 0)")
    ap.add_argument("--delay-max", type=float, default=0.0,
                    help="max think delay seconds (default 0)")
    ap.add_argument("--run-timeout", type=float, default=45.0,
                    help="max seconds to poll a run (default 45)")
    ap.add_argument("--only", default="",
                    help="comma-separated pids; skip the live listing phase")
    ap.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    ap.add_argument("--catalogue", type=Path, default=DEFAULT_CATALOGUE,
                    help="live_catalogue.json with fresh coordinates")
    ap.add_argument("--progress", type=Path,
                    default=Path(__file__).with_name("solve_free_progress.json"))
    args = ap.parse_args(argv)

    only = {int(x) for x in args.only.split(",") if x.strip()}
    if args.catalogue.exists():
        data = json.loads(args.catalogue.read_text(encoding="utf-8"))
        rows = []
        for item in data.get("problems", []):
            pid = item["program_id"]
            if not has_payload(pid, args.root / "solutions"):
                continue
            rows.append({
                "program_id": pid,
                "title": item.get("title") or str(pid),
                "level": int(item["level"]),
                "category": int(item["category_index"]),
                "track": int(item["track_index"]),
                "set_index": int(item["set_index"]),
            })
        from_catalogue = True
    else:
        rows = candidates(args.root)
        from_catalogue = False
    if only:
        rows = [r for r in rows if r["program_id"] in only]
    if not rows:
        print("no free-code candidates left")
        return 0
    site = Skillrack()
    account = site.ensure()
    print(f"account: {account.name if account else '?'}")
    listed = rows if (only or from_catalogue) else live_unsolved(site, rows)
    by_level = collections.Counter(r["level"] for r in listed)
    print(f"{len(rows)} statement candidates; {len(listed)} still listed unsolved "
          f"(by level: {dict(sorted(by_level.items()))}); "
          f"{len(rows) - len(listed)} already solved/absent")
    for row in listed[:20]:
        print(f"  [{row['program_id']}] L{row['level']} {row['title']}")
    if len(listed) > 20:
        print(f"  ... and {len(listed) - 20} more")
    if args.plan:
        return 0

    progress = {"solved": {}, "failed": {}, "skipped": {}}
    if args.progress.exists():
        try:
            progress = json.loads(args.progress.read_text(encoding="utf-8"))
        except ValueError:
            pass
    if not args.yes:
        if input(f"Solve {len(listed)} free-code problems for real? "
                 "[y/N]: ").lower() != "y":
            print("aborted")
            return 1

    target = len(listed) if args.count <= 0 else min(args.count, len(listed))
    solved = failed = skipped = 0
    for index, row in enumerate(listed[:target]):
        if index and not (args.delay_min == args.delay_max == 0):
            time.sleep(random.uniform(args.delay_min, args.delay_max))
        pid = row["program_id"]
        print(f"\n=== [{index + 1}/{target}] {pid} L{row['level']} {row['title']}",
              flush=True)
        try:
            outcome = solve_row(site, row, args.root, args.run_timeout)
        except Exception as exc:  # noqa: BLE001
            print(f"unexpected {type(exc).__name__}: {exc}")
            outcome = "failed"
        print(f"-> {outcome.upper()}", flush=True)
        key = str(pid)
        if outcome == "solved":
            solved += 1
            progress["solved"][key] = row["title"]
            progress["failed"].pop(key, None)
            progress["skipped"].pop(key, None)
        elif outcome == "failed":
            failed += 1
            progress["failed"][key] = row["title"]
        else:
            skipped += 1
            progress["skipped"][key] = row["title"]
        args.progress.write_text(json.dumps(progress, indent=1), encoding="utf-8")
        site.save()

    print(f"\ndone: {solved} solved, {failed} failed, {skipped} skipped "
          f"(of {target})")
    return 0 if solved else 1


if __name__ == "__main__":
    raise SystemExit(main())
