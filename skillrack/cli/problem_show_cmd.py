"""problems show command (detail page + optional captcha image save)."""

from __future__ import annotations

import argparse

import httpx

from .. import problems, session
from ..solver.captcha_store import save_captcha_image, save_captcha_out
from ..watch import watch_session
from .context import fail, require_client, save_session
from .watch_mirror_cmds import mirror_after


def cmd_problems_show(args: argparse.Namespace) -> int:
    with watch_session(require_client() if args.watch else None,
                       enabled=args.watch,
                       shot_dir=args.watch_dir) as watcher:
        code = _show_inner(args)
        mirror_after(
            watcher, level=args.level, category=args.category, track=args.track,
            set_index=args.set_index, problem_index=args.problem,
            program_id=args.program_id, editor=False,
        )
        return code


def save_captcha_arg(detail, args: argparse.Namespace) -> tuple[object | None, int]:
    captcha_dir = getattr(args, "captcha_dir", None)
    if not (args.captcha_out or captcha_dir):
        return None, 0
    if detail.captcha_png is None:
        return None, fail("no captcha image on the detail page")
    try:
        if args.captcha_out:
            return save_captcha_out(detail.captcha_png, args.captcha_out), 0
        return save_captcha_image(
            detail.captcha_png, directory=captcha_dir,
            program_id=detail.program_id,
        ), 0
    except OSError as exc:
        return None, fail(f"cannot write captcha image: {exc}")


def print_detail(detail, saved, *, show_set: bool = True) -> None:
    """Shared detail block for `problems show` and `daily show`."""
    print(f"ProgramID: {detail.program_id}")
    if show_set and detail.set_title:
        print(f"Set:       {detail.set_title}")
    print(f"Title:     {detail.title}")
    if detail.time_limit_ms is not None:
        print(f"Time limit: {detail.time_limit_ms} millisecs")
    if detail.statement:
        print()
        print(detail.statement)
    if saved is not None:
        print(f"\ncaptcha image saved to {saved}")
    elif detail.captcha_present:
        print("\ncaptcha: present (use --captcha-out/--captcha-dir to save the image)")
    else:
        print("\ncaptcha: none")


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
    save_session(client)
    saved, code = save_captcha_arg(detail, args)
    if code:
        return code
    print_detail(detail, saved)
    return 0
