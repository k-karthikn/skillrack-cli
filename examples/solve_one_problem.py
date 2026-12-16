"""Solve ONE problem end-to-end via the library: login -> solve -> result.

Prerequisite (once): store your password (OS keyring, else a private 0600
file) -- either `uv run skillrack-cli login`, or let this script prompt you
(getpass, stored via credentials.store_password; never put it in argv/env
files). Session cookies are then cached 0600 and reused by `ensure()`.

Usage (safe custom test first -- marks NOTHING solved):
    uv run python examples/solve_one_problem.py \
        --level 2 --category 0 --track 1 --set 0 --program-id 9862 \
        --blanks "void,int N,N>0,N-1,N" \
        --custom-input "5" --custom-expected "1 2 3 4 5"

Real run (a passing Run marks the problem solved, irreversibly):
    uv run python examples/solve_one_problem.py --real \
        --level 2 --category 0 --track 1 --set 0 --program-id 9862 \
        --blanks "void,int N,N>0,N-1,N"

Free-code problems instead of --blanks:  --file sol.py   (whole program)

Don't know the indices? Browse read-only after login:
    site.levels() -> site.categories(level) -> site.tracks(level, category)
    -> site.sets(level, category, track)
    -> site.problems_list(level, category, track, set_index)
    -> site.problem(level, category, track, set_index, program_id=pid)
"""

from __future__ import annotations

import argparse
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import httpx

from skillrack import Skillrack, credentials, session, solver


def ask_captcha(challenge: solver.CaptchaChallenge) -> int | None:
    """Fallback when the bitmap decoder fails: show the saved PNG, ask."""
    print(f"captcha decode failed; image saved to {challenge.image_path}")
    raw = input("captcha answer (blank to skip): ").strip()
    return int(raw) if raw.isdigit() else None


def logged_in_site() -> Skillrack:
    """Skillrack client logged in via cached cookies or a fresh login."""
    site = Skillrack(watch=False)
    account = site.ensure()  # saved cookies, else stored-password login
    if account is not None:
        print(f"logged in as {account.name} ({account.login_id})")
        return site
    print("no saved session -- logging in (stored for future runs):")
    username = input("login id (roll@college): ").strip()
    password = getpass.getpass("password: ")
    credentials.store_password(username, password)
    session.authenticate(username, password)  # saves cookies 0600
    site = Skillrack(watch=False)  # fresh client loads the saved cookies
    account = site.ensure()
    print(f"logged in as {account.name} ({account.login_id})")
    return site


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--level", type=int, default=2)
    parser.add_argument("--category", type=int, default=0)
    parser.add_argument("--track", type=int, default=1)
    parser.add_argument("--set", type=int, default=0)
    parser.add_argument("--program-id", type=int, required=True)
    parser.add_argument("--blanks", help='fill-in-the-blanks answers, '
                                         'comma-separated: "void,int N,N>0"')
    parser.add_argument("--file", type=Path, help="free-code solution file")
    parser.add_argument("--custom-input", default="")
    parser.add_argument("--custom-expected", default="")
    parser.add_argument("--real", action="store_true",
                        help="real evaluation (marks solved on success)")
    args = parser.parse_args()

    if bool(args.blanks) == bool(args.file):
        parser.error("give exactly one of --blanks / --file")
    blanks = args.blanks.split(",") if args.blanks else None
    code = args.file.read_text(encoding="utf-8") if args.file else None

    try:
        site = logged_in_site()
    except (session.AuthError, httpx.HTTPError) as exc:
        print(f"login failed: {exc}", file=sys.stderr)
        return 2

    custom = None if args.real else (args.custom_input, args.custom_expected)
    if args.real and input(
        "REAL run marks this problem solved on success. Continue? [y/N] "
    ).strip().lower() not in {"y", "yes"}:
        return 1

    try:
        result = site.solve_problem(
            args.level, args.category, args.track, args.set,
            program_id=args.program_id, blanks=blanks, code=code,
            custom=custom, captcha_prompt=ask_captcha,
        )
    except solver.CaptchaRequired as exc:
        print(f"captcha needed (saved {exc.image_path}) -- retry with "
              "the answer: captcha_answer=<int>", file=sys.stderr)
        return 2
    except (solver.SolverError, httpx.HTTPError) as exc:
        print(f"solve failed: {exc}", file=sys.stderr)
        return 2

    print(result.text.strip())
    verdict = {True: "PASS", False: "FAIL", None: "UNKNOWN"}[result.success]
    kind = "custom test" if result.custom else "real run"
    print(f"{verdict} ({kind}, polls={result.polls})")
    return 0 if result.success else 1


if __name__ == "__main__":
    raise SystemExit(main())
