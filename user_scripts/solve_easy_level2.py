#!/usr/bin/env python3
"""Solve the N easiest unsolved problems of one level, with a live browser watch.

"Easy" = most solved by others (catalogue `solved_by`, desc); the site lists
only unsolved problems, so candidates are all still owed.

Safety: read-only until a confirmed Run. `--plan` lists candidates only; a
passing Run marks the problem solved and cannot be undone. Payloads come from
--solutions-dir as <pid>.c (free) or <pid>.blanks (multifib JSON); without
one the statement is printed and a path prompted. The watch browser replays
the drill-down after each run (details: user_scripts/README.md).

    uv run python user_scripts/solve_easy_level2.py --plan
    uv run python user_scripts/solve_easy_level2.py --count 6
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import httpx  # noqa: E402

from skillrack_cli import Skillrack, problems, session, solver  # noqa: E402
from skillrack_cli.cli.captcha_prompt import prompt_for_captcha  # noqa: E402

try:  # run as a script (user_scripts/ on sys.path)
    from easy_catalogue import (  # noqa: E402
        DEFAULT_SOLUTIONS,
        load_level,
        payload_for,
        read_payload,
        show,
        walk,
    )
except ImportError:  # imported as a module (user_scripts.easy_catalogue)
    from user_scripts.easy_catalogue import (  # noqa: E402
        DEFAULT_SOLUTIONS,
        load_level,
        payload_for,
        read_payload,
        show,
        walk,
    )


def solve_one(site: Skillrack, watcher, row: dict, args) -> str:
    """Open -> (prompt for payload) -> real Run -> mirror. Returns a tally key."""
    pid = row["program_id"]
    found = payload_for(pid, args.solutions_dir)
    if found is None:
        detail = site.problem(args.level, row["category"], row["track"],
                              row["set_index"], program_id=pid)
        print(f"\n--- {pid}  {row['title']}\n{detail.statement.strip()[:1500]}\n")
        raw = input(f"path to {pid}.c / {pid}.blanks (blank = skip): ").strip()
        if not raw:
            return "skipped"
        found = read_payload(Path(raw).expanduser())
    code, blanks = found
    try:
        result = site.solve_problem(
            args.level, row["category"], row["track"], row["set_index"],
            program_id=pid, code=code, blanks=blanks,
            captcha_prompt=prompt_for_captcha, watcher=watcher)
    except solver.CaptchaRequired as exc:
        print(f"captcha needed (saved {exc.image_path}) -- skipping {pid}")
        return "skipped"
    except (solver.SolverError, problems.ProblemsError,
            session.AuthError, httpx.HTTPError) as exc:
        print(f"failed {pid}: {exc}")
        return "failed"
    print((result.text or "(no result text)").strip()[:600])
    return "solved" if result.success else "failed"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--level", type=int, default=2,
                        help="programming level to pick from (default 2)")
    parser.add_argument("--count", type=int, default=6,
                        help="problems to solve (default 6)")
    parser.add_argument("--attempts", type=int, default=None,
                        help="rows to try before giving up (default 2x count)")
    parser.add_argument("--match", default=None,
                        help="only titles matching this regex")
    parser.add_argument("--solutions-dir", type=Path, default=DEFAULT_SOLUTIONS)
    parser.add_argument("--plan", action="store_true",
                        help="list candidates only; no site changes")
    parser.add_argument("--refresh", action="store_true",
                        help="ignore the cached catalogue")
    parser.add_argument("--no-watch", action="store_true",
                        help="do not open the headed browser mirror")
    parser.add_argument("--watch-dir", default="watch-shots")
    parser.add_argument("--yes", "-y", action="store_true",
                        help="skip the confirmation prompt")
    args = parser.parse_args(argv)
    args.attempts = args.attempts or args.count * 2

    site = Skillrack(watch=not args.no_watch, watch_dir=args.watch_dir)
    try:
        account = site.ensure()
    except (session.AuthError, httpx.HTTPError) as exc:
        print(f"login/session failed: {exc}\nrun: skillrack-cli login")
        return 2
    print(f"account: {getattr(account, 'name', None) or '?'} "
          f"({getattr(account, 'login_id', None) or '?'})")

    rows = list(walk(load_level(site, args.level, args.refresh)))
    if args.match:
        regex = re.compile(args.match, re.I)
        rows = [row for row in rows if regex.search(row["title"])]
    rows.sort(key=lambda row: row["solved_by"], reverse=True)
    rows = rows[: args.attempts]
    if not rows:
        print(f"no unsolved level-{args.level} problems match -- nothing to do")
        return 0
    show(rows, args.solutions_dir)
    if args.plan:
        print("\nplan only: nothing was opened, run, or changed.")
        return 0
    if not args.yes:
        answer = input(f"\nsolve up to {args.count} of these (real Run marks them"
                       " solved) [y/N]: ").strip().lower()
        if answer not in {"y", "yes"}:
            return 1

    tally = {"solved": 0, "failed": 0, "skipped": 0}
    with site.watch_context() as watcher:
        for row in rows:
            if tally["solved"] >= args.count:
                break
            print(f"\n[{tally['solved']}/{args.count}] {row['program_id']}"
                  f"  {row['title'][:60]}")
            tally[solve_one(site, watcher, row, args)] += 1
    print(f"\nsolved {tally['solved']}  failed {tally['failed']}"
          f"  skipped {tally['skipped']}")
    return 0 if tally["solved"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
