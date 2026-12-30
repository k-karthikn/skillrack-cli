"""Solve scheduled SkillRack code tests for multiple accounts (one script).

Reads accounts from a verified.json-shaped file (reg/login_id/phone) or a
generic accounts file (.json/.jsonl/.csv with login_id+password/phone).
Authenticates each account in memory on its own fresh httpx client (never
writes the shared cookie file), finds the scheduled "Programming Test"
dynamically by title, and solves it via codetests.solve_test.

Passwords are used only in memory and never printed or written to the log.

Usage (from the skillrack-cli checkout):
    PYTHONPATH=. uv run python scripts/solve_verified_codetests.py --list-only
    PYTHONPATH=. uv run python scripts/solve_verified_codetests.py --skip 3 --workers 4
    PYTHONPATH=. uv run python scripts/solve_verified_codetests.py --only 113224041213,113224041177@vec
    PYTHONPATH=. uv run python scripts/solve_verified_codetests.py --accounts-file /tmp/opencode/accounts.json --workers 4

Run --list-only first to verify logins and scheduled rows read-only.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from threading import Lock

import httpx

from skillrack import codetests, problems, session, solver

_EXAMPLE = (
    Path(__file__).resolve().parents[1] / "user_scripts" / "codetest_solutions_1434.py"
)
_spec = importlib.util.spec_from_file_location("codetest_solutions_1434", _EXAMPLE)
_example = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_example)
SOLUTIONS = _example.SOLUTIONS

DEFAULT_VERIFIED = (
    "/home/karthi/Projects/skillrack-automations/data/verified/verified.json"
)


def pick_code_test(tests):
    """Choose the scheduled code test by title, never by a fixed ref/id."""
    return next((t for t in tests if "Programming Test" in t.title), None)


def login_client(login_id: str, password: str):
    """Log in on a fresh client without writing the shared cookie file.

    Safe for concurrent workers (each account gets its own client/cookie jar).
    Never retries a rejected password.
    """
    errors: list[str] = []
    for base in session.BASE_URLS:
        client = session.new_client(base)
        try:
            session.login(client, login_id, password)
        except session.RejectedLogin:
            raise
        except session.AuthError as exc:
            errors.append(f"{base}: {exc}")
            continue
        ok, account = session.probe_session(client)
        if ok:
            return client, (account or session.Account(username=login_id))
        errors.append(f"{base}: not authenticated after login")
    raise session.AuthError(" | ".join(errors) or "login failed")


def _read_accounts(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".jsonl":
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    if path.suffix == ".csv":
        import csv
        import io

        return list(csv.DictReader(io.StringIO(text)))
    data = json.loads(text)
    if isinstance(data, list):
        return data
    raise ValueError("accounts file must be a JSON list, .jsonl, or .csv")


def _normalize(entry: dict) -> dict:
    reg = str(entry.get("reg") or entry.get("username") or entry.get("login_id") or "")
    login_id = (
        entry.get("login_id") or entry.get("username") or (f"{reg}@vec" if reg else "")
    )
    password = entry.get("phone") or entry.get("password") or ""
    name = entry.get("name") or login_id
    return {"reg": reg, "login_id": login_id, "phone": password, "name": name}


def account_session(entry: dict):
    reg = entry["reg"]
    login_id = entry["login_id"] or f"{reg}@vec"
    client, _account = login_client(login_id, entry["phone"])
    return client, reg, login_id


def _solve_one(pos: int, entry: dict, *, list_only: bool, captcha_dir: str) -> dict:
    row = {
        "pos": pos,
        "name": entry["name"],
        "reg": entry["reg"],
        "login_id": entry["login_id"],
    }
    try:
        client, row["reg"], row["login_id"] = account_session(entry)
        tests = codetests.list_scheduled(client)
        row["scheduled"] = [
            {
                "index": t.index,
                "ref": t.ref_id,
                "title": t.title,
                "window": t.window,
            }
            for t in tests
        ]
        chosen = pick_code_test(tests)
        if list_only or chosen is None:
            row["status"] = "listed" if list_only else "no_code_test"
        else:
            outcomes = codetests.solve_test(
                client,
                index=chosen.index,
                solutions=SOLUTIONS,
                captcha_prompt=None,
                captcha_dir=captcha_dir,
            )
            row["status"] = "solved"
            row["outcomes"] = [
                {
                    "program_id": o.program_id,
                    "title": o.title,
                    "success": o.result.success,
                }
                for o in outcomes
            ]
    except (
        codetests.CodeTestError,
        httpx.HTTPError,
        OSError,
        problems.ProblemsError,
        session.AuthError,
        session.RejectedLogin,
        solver.SolverError,
        ValueError,
    ) as exc:
        row["status"] = "error"
        row["error"] = f"{type(exc).__name__}: {exc}"
    return row


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--verified",
        default=DEFAULT_VERIFIED,
        help="accounts JSON (verified.json shape: reg/login_id/phone)",
    )
    parser.add_argument(
        "--accounts-file",
        help="accounts file (.json/.jsonl/.csv) with login_id+password/phone",
    )
    parser.add_argument(
        "--skip", type=int, default=0, help="skip the first N accounts in the list"
    )
    parser.add_argument(
        "--only",
        help="comma-separated reg numbers or login_ids to select",
    )
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument(
        "--list-only",
        action="store_true",
        help="authenticate and list scheduled tests only (no solving)",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=1,
        help="solve this many accounts in parallel (default: 1)",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.2,
        help="seconds between starting accounts (per slot)",
    )
    parser.add_argument("--captcha-dir", default="/tmp/opencode/captcha-shots")
    parser.add_argument("--log", default="/tmp/opencode/codetest-batch.jsonl")
    args = parser.parse_args(argv)

    source = Path(args.accounts_file) if args.accounts_file else Path(args.verified)
    all_accounts = [_normalize(e) for e in _read_accounts(source)]
    if args.only:
        wanted = {v.strip() for v in args.only.split(",") if v.strip()}
        targets = [
            (pos, entry)
            for pos, entry in enumerate(all_accounts)
            if entry["reg"] in wanted or entry["login_id"] in wanted
        ]
        found = {entry["reg"] for _, entry in targets} | {
            entry["login_id"] for _, entry in targets
        }
        missing = wanted - found
        if missing:
            parser.error(f"--only accounts not found: {sorted(missing)}")
    else:
        targets = list(enumerate(all_accounts[args.skip :], args.skip))
        if args.limit is not None:
            targets = targets[: args.limit]

    log_path = Path(args.log)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    solved = errors = 0
    lock = Lock()

    def run_one(pos_entry):
        pos, entry = pos_entry
        row = _solve_one(
            pos, entry, list_only=args.list_only, captcha_dir=args.captcha_dir
        )
        with lock:
            with log_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            ids = [o["program_id"] for o in row.get("outcomes", [])]
            print(
                f"[{pos}] {row.get('reg', '?')} {row['status']} "
                f"tests={len(row.get('scheduled', []))} {ids} "
                f"{row.get('error', '')}".rstrip(),
                flush=True,
            )
        return row

    workers = max(1, args.workers)
    if workers == 1:
        rows = []
        for item in targets:
            rows.append(run_one(item))
            time.sleep(args.delay)
    else:
        rows = []
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = []
            for item in targets:
                futures.append(pool.submit(run_one, item))
                time.sleep(args.delay)
            for future in as_completed(futures):
                rows.append(future.result())

    for row in rows:
        if row["status"] == "solved":
            solved += 1
        if row["status"] == "error":
            errors += 1
    print(f"DONE total={len(rows)} solved={solved} errors={errors}", flush=True)
    return 0 if errors == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
