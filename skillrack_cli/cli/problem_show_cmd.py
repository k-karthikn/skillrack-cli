"""problems show command (detail page + optional captcha image save)."""

from __future__ import annotations

import argparse
from pathlib import Path

import httpx

from .. import problems, session
from ..watch import watch_session
from .watch_mirror_cmds import mirror_after
from .context import fail, require_client


def cmd_problems_show(args: argparse.Namespace) -> int:
    with watch_session(require_client(), enabled=args.watch,
                       shot_dir=args.watch_dir) as watcher:
        code = _show_inner(args)
        mirror_after(
            watcher, level=args.level, category=args.category, track=args.track,
            set_index=args.set_index, problem_index=args.problem,
            program_id=args.program_id, editor=False,
        )
        return code


def _show_inner(args: argparse.Namespace) -> int:
    client = require_client()
    if client is None:
        return fail("not logged in -- run 'login' first")
    try:
        detail = problems.get_problem_detail(
            client,
            args.level,
            args.category,
            args.track,
            args.set_index,
            problem_index=args.problem,
            program_id=args.program_id,
        )
    except httpx.HTTPError as exc:
        return fail(f"network error: {exc}")
    except (problems.ProblemsError, session.AuthError) as exc:
        return fail(str(exc))
    session.save_cookies(client)
    if args.captcha_out:
        if detail.captcha_png is None:
            return fail("no captcha image on the detail page")
        try:
            Path(args.captcha_out).write_bytes(detail.captcha_png)
        except OSError as exc:
            return fail(f"cannot write captcha image: {exc}")
    print(f"ProgramID: {detail.program_id}")
    if detail.set_title:
        print(f"Set:       {detail.set_title}")
    print(f"Title:     {detail.title}")
    if detail.time_limit_ms is not None:
        print(f"Time limit: {detail.time_limit_ms} millisecs")
    if detail.statement:
        print()
        print(detail.statement)
    if args.captcha_out:
        print(f"\ncaptcha image saved to {args.captcha_out}")
    elif detail.captcha_present:
        print("\ncaptcha: present (use --captcha-out to save the image)")
    else:
        print("\ncaptcha: none")
    return 0
