"""daily show/open/solve: Daily Challenge (DC) and Daily Test (DT)."""

from __future__ import annotations

import argparse

from .. import daily
from .captcha_prompt import prompt_for_captcha
from .context import guarded, open_editor_guarded, require_client
from .problem_show_cmd import save_captcha_arg
from .solver_cmds import print_editor, solve_inner


def _print_program(program: daily.DailyProgram, saved) -> None:
    print(f"{program.label} ({program.kind})")
    print(f"ProgramID: {program.program_id}")
    print(f"Title:     {program.title}")
    if program.time_limit_ms is not None:
        print(f"Time limit: {program.time_limit_ms} millisecs")
    if program.statement:
        print()
        print(program.statement)
    if saved is not None:
        print(f"\ncaptcha image saved to {saved}")
    elif program.captcha_present:
        print("\ncaptcha: present (use --captcha-out/--captcha-dir to save the image)")
    else:
        print("\ncaptcha: none")


def cmd_daily_show(args: argparse.Namespace) -> int:
    program, code = guarded(
        lambda client: daily.get_daily(client, args.kind),
        errors=(daily.DailyError,),
    )
    if code:
        return code
    if program.completed:
        print(f"{program.label} ({program.kind}): already completed today")
        return 0
    saved, code = save_captcha_arg(program, args)
    if code:
        return code
    _print_program(program, saved)
    return 0


def _opener(args: argparse.Namespace):
    def open_daily(client):
        return daily.open_daily(
            client, args.kind,
            captcha_answer=args.captcha,
            captcha_prompt=prompt_for_captcha,
            captcha_out=args.captcha_out,
            captcha_dir=args.captcha_dir,
        )
    return open_daily


def cmd_daily_open(args: argparse.Namespace) -> int:
    _client, editor, code = open_editor_guarded(
        require_client, args, opener=_opener(args)
    )
    if code:
        return code
    print_editor(editor)
    return 0


def cmd_daily_solve(args: argparse.Namespace) -> int:
    return solve_inner(args, opener=_opener(args))
