"""Harvest site View Solution code into skillrack-solutions (test acct only).

WARNING: viewing official solutions on unsolved problems may cost points
on the site (docs/02-problems.md) -- waived only on test accounts. This
script only opens editors read-only via solver.view_solution(); it never
saves or runs anything.

Modes:
  (default)   rescan levels 2-6 live, then try view_solution for every
              listed program that exists in the solutions repo; progress
              is saved after each program (safe to re-run / resume).
  --apply     write every harvested language to solutions/<pid>.<ext>
              (replace existing, create missing), mark statement
              site-viewed. Programs with no site code (or .blanks) keep
              authored files.

Outputs (never commit; may contain site code):
  /tmp/opencode/rescan_live.json    live pid -> coordinates/title
  /tmp/opencode/site_solutions.json pid -> {solutions, error, ...}
"""

from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

from skillrack import solver
from skillrack.cli.context import session_client
from skillrack.problems.api import (
    list_categories,
    list_problems,
    list_sets,
    list_tracks,
)

SOLUTIONS_REPO = Path.home() / "Projects" / "skillrack-solutions"
LIVE_JSON = Path("/tmp/opencode/rescan_live.json")
HARVEST_JSON = Path("/tmp/opencode/site_solutions.json")
EXT_TO_LANG = {"py": "Python3", "c": "C", "java": "Java",
               "cpp": "CPP23", "sql": "SQL"}


def rescan(client) -> dict[str, dict]:
    """Enumerate levels 2-6 live: pid -> coords/title (read-only)."""
    live: dict[str, dict] = {}
    for level in (2, 3, 4, 5, 6):
        for ci, _c in enumerate(list_categories(client, level)):
            for ti, _t in enumerate(list_tracks(client, level, ci)):
                for si, _s in enumerate(list_sets(client, level, ci, ti)):
                    for pi, p in enumerate(
                            list_problems(client, level, ci, ti, si)):
                        live[str(p.program_id)] = {
                            "level": level, "category": ci, "track": ti,
                            "set": si, "problem_index": pi,
                            "title": p.title, "program_id": p.program_id,
                        }
        LIVE_JSON.parent.mkdir(parents=True, exist_ok=True)
        LIVE_JSON.write_text(json.dumps(live, indent=2))
        print(f"rescan L{level}: cumulative {len(live)}", flush=True)
    return live


def repo_pids() -> dict[int, Path]:
    out = {}
    for p in (SOLUTIONS_REPO / "solutions").iterdir():
        stem = p.name.split(".")[0]
        if stem.isdigit():
            out[int(stem)] = p
    return out


def load_json(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def harvest(client, live: dict, only: set[int] | None, limit: int) -> dict:
    data = load_json(HARVEST_JSON)
    files = repo_pids()
    targets = [pid for pid in sorted(
        int(k) for k in live if int(k) in files)
        if only is None or pid in only]
    done = tried = consec_err = 0
    for pid in targets:
        rec = data.get(str(pid))
        if rec and not rec.get("error"):
            continue  # already tried (solution or {} recorded)
        if limit and tried >= limit:
            break
        tried += 1
        loc = live[str(pid)]
        rec = {"program_id": pid, "title": loc["title"], **loc}
        for attempt in (1, 2):
            try:
                rec["solutions"] = solver.view_solution(
                    client, loc["level"], loc["category"], loc["track"],
                    loc["set"], program_id=pid)
                rec.pop("error", None)
                break
            except Exception as exc:  # captcha/viewstate/transient
                rec["error"] = f"{type(exc).__name__}: {exc}"[:300]
                if attempt == 1:
                    time.sleep(2)
        data[str(pid)] = rec
        HARVEST_JSON.parent.mkdir(parents=True, exist_ok=True)
        HARVEST_JSON.write_text(json.dumps(data, ensure_ascii=False,
                                           indent=2))
        keys = list(rec.get("solutions") or {})
        done += 1
        consec_err = consec_err + 1 if rec.get("error") else 0
        print(f"[{done}] {pid} {loc['title'][:40]} langs={keys} "
              f"err={rec.get('error', '')[:60]}", flush=True)
        if consec_err >= 15:
            raise SystemExit("aborted: 15 consecutive errors "
                             "(session?); progress saved, re-run to resume")
        time.sleep(0.5)
    return data


LANG_TO_EXT = {"c": "c", "java": "java", "python3": "py",
               "cpp23": "cpp", "cpp": "cpp", "sql": "sql"}


def apply_harvest(data: dict) -> tuple[int, list[str]]:
    """Write every harvested language: replace existing, create missing.

    Returns (programs written, notes). Multifib (.blanks) programs keep
    their blanks file; statement language_used is left unchanged.
    """
    applied, notes = 0, []
    sols_dir = SOLUTIONS_REPO / "solutions"
    for pid_s, rec in sorted(data.items(), key=lambda kv: int(kv[0])):
        sols = rec.get("solutions") or {}
        if rec.get("error"):
            notes.append(f"{pid_s}: harvest error, kept authored")
            continue
        if not sols:
            continue
        if (sols_dir / f"{pid_s}.blanks").exists():
            notes.append(f"{pid_s}: multifib, kept blanks")
            continue
        written = []
        for label, code in sols.items():
            ext = LANG_TO_EXT.get(label.lower())
            if not ext or not code.strip():
                notes.append(f"{pid_s}: skipped lang {label!r}")
                continue
            (sols_dir / f"{pid_s}.{ext}").write_text(code.strip() + "\n")
            written.append(ext)
        if not written:
            continue
        stmt = SOLUTIONS_REPO / "statements" / f"{pid_s}.md"
        if stmt.exists():
            text = stmt.read_text()
            text2 = re.sub(r'^status:.*$', 'status: "site-viewed"',
                           text, count=1, flags=re.M)
            if text2 != text:
                stmt.write_text(text2)
        applied += 1
    return applied, notes


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true",
                    help="rewrite files from harvested JSON, then exit")
    ap.add_argument("--rescan-only", action="store_true")
    ap.add_argument("--skip-rescan", action="store_true",
                    help="reuse /tmp/opencode/rescan_live.json")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--pids", default="",
                    help="comma list to restrict the harvest")
    args = ap.parse_args()

    if args.apply:
        data = load_json(HARVEST_JSON)
        applied, notes = apply_harvest(data)
        print(f"applied {applied}")
        for n in notes:
            print(" ", n)
        return

    client, _acct = session_client()
    if args.skip_rescan and LIVE_JSON.exists():
        live = load_json(LIVE_JSON)
    else:
        live = rescan(client)
    files = repo_pids()
    missing = sorted(set(files) - {int(k) for k in live})
    extra = sorted({int(k) for k in live} - set(files))
    print(f"live={len(live)} repo={len(files)} "
          f"repo-not-listed={missing} live-not-in-repo={extra}")
    if args.rescan_only:
        return
    only = ({int(x) for x in args.pids.split(",") if x.strip()}
            if args.pids else None)
    data = harvest(client, live, only, args.limit)
    ok = sum(1 for r in data.values() if r.get("solutions"))
    err = sum(1 for r in data.values() if r.get("error"))
    print(f"harvested: {len(data)} tried, {ok} with site code, {err} errors; "
          f"run with --apply to rewrite files")


if __name__ == "__main__":
    main()
