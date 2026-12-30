"""codetest list/solve commands."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import httpx

from .. import codetests, problems, solver
from .captcha_prompt import prompt_for_captcha
from .context import fail, guarded


def cmd_codetest_list(args: argparse.Namespace) -> int:
    tests, code = guarded(
        codetests.list_scheduled, (codetests.CodeTestError,)
    )
    if code:
        return code
    if not tests:
        print("No test has been scheduled.")
        return 0
    for test in tests:
        details = [f"index={test.index}"]
        if test.ref_id is not None:
            details.append(f"ref={test.ref_id}")
        if test.window:
            details.append(test.window)
        print(f"{test.title} ({', '.join(details)})")
    return 0


def _solutions(args: argparse.Namespace) -> tuple[dict[int, str] | None, int]:
    if not args.solutions_file:
        return None, 0
    try:
        raw = json.loads(Path(args.solutions_file).read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise TypeError("expected a JSON object mapping ProgramID to code")
        return {int(key): str(value) for key, value in raw.items()}, 0
    except (OSError, TypeError, ValueError) as exc:
        fail(f"invalid --solutions-file: {exc}", 2)
        return None, 2


def cmd_codetest_solve(args: argparse.Namespace) -> int:
    if not args.yes:
        return fail(
            "starting a scheduled test and submitting real runs is "
            "state-changing -- pass --yes to confirm", 2,
        )
    solutions, code = _solutions(args)
    if code:
        return code

    def action(c: httpx.Client) -> list[codetests.ChallengeOutcome]:
        return codetests.solve_test(
            c,
            index=args.index,
            ref_id=args.ref,
            language=args.lang,
            solutions=solutions,
            captcha_answer=args.captcha,
            captcha_prompt=prompt_for_captcha,
            captcha_out=args.captcha_out,
            captcha_dir=args.captcha_dir,
            timeout_s=args.timeout,
        )

    outcomes, code = guarded(
        action,
        (codetests.CodeTestError, solver.SolverError,
         problems.ProblemsError, ValueError),
    )
    if code:
        return code
    for outcome in outcomes:
        print(f"passed: {outcome.program_id} {outcome.title}")
    print("You have successfully completed the test.")
    return 0
