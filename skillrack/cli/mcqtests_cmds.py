"""mcqtest catalogue/schedule commands."""

from __future__ import annotations

import argparse
import json

import httpx

from .. import mcqtests
from .context import fail, guarded


def cmd_mcqtest_catalogue(args: argparse.Namespace) -> int:
    def action(c: httpx.Client) -> list[mcqtests.CatalogueTest]:
        return mcqtests.fetch_catalogue(c, category=args.category, page=args.page)

    tests, code = guarded(action, (mcqtests.McqTestError, ValueError))
    if code:
        return code
    if args.json:
        print(json.dumps([vars(t) for t in tests], indent=2))
        return 0
    for test in tests:
        meta = " | ".join(
            part
            for part in (
                test.level,
                f"{test.duration_mins} mins" if test.duration_mins else None,
            )
            if part
        )
        print(f"[{test.row}] {test.title} ({meta})")
        print(f"    {test.description}")
    if not tests:
        return fail("no tests found in catalogue", 1)
    return 0


def cmd_mcqtest_schedule(args: argparse.Namespace) -> int:
    if not args.yes:
        return fail(
            "scheduling an MCQ test is state-changing (may deduct wallet "
            "points and creates a scheduled test) -- pass --yes to confirm",
            2,
        )

    def action(c: httpx.Client) -> str:
        from ..mcqtests.exam import schedule_test

        return schedule_test(
            c, args.category, title=args.title, page=args.page
        )

    result, code = guarded(action, (mcqtests.McqTestError, ValueError))
    if code:
        return code
    text = result if isinstance(result, str) else str(result)
    # Show a compact confirmation; the site usually renders a success message.
    snippet = " ".join(text.split())
    marker = "MCQ Aptitude Test Scheduled Successfully"
    if marker.lower() in snippet.lower():
        print(marker + " (see testhome).")
    else:
        print("Schedule request submitted. Check `mcqtest`/testhome for status.")
    return 0
