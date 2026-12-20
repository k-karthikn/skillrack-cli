"""`daily` subcommand registration (Daily Challenge DC / Daily Test DT)."""

from __future__ import annotations

from .daily_cmds import cmd_daily_open, cmd_daily_show, cmd_daily_solve
from .solver_parser import add_captcha, add_solve_options

KIND_HELP = "DC = Daily Challenge (code), DT = Daily Test (default: DC)"
KIND_CHOICES = ["DC", "DT"]


def add_daily_subparser(sub) -> None:
    daily_cmd = sub.add_parser(
        "daily",
        help="Daily Challenge (DC) / Daily Test (DT): show, open editor, solve "
        "(httpx only; never mirrored in a browser -- the page watches blur)",
    )
    daily_sub = daily_cmd.add_subparsers(dest="daily_command", required=True)

    p_show = daily_sub.add_parser(
        "show", help="print today's daily program (statement + captcha)"
    )
    p_show.add_argument("--kind", choices=KIND_CHOICES, default="DC",
                        help=KIND_HELP)
    p_show.add_argument("--captcha-out",
                        help="save the captcha PNG to this exact path")
    p_show.add_argument("--captcha-dir",
                        help="save the captcha PNG into this folder")
    p_show.set_defaults(func=cmd_daily_show)

    p_open = daily_sub.add_parser(
        "open",
        help="unlock the daily editor read-only (captcha gate only; "
        "saves and runs nothing)",
    )
    p_open.add_argument("--kind", choices=KIND_CHOICES, default="DC",
                        help=KIND_HELP)
    add_captcha(p_open)
    p_open.set_defaults(func=cmd_daily_open)

    p_solve = daily_sub.add_parser(
        "solve",
        help="open the daily editor and Save/Run a solution "
        "(a real run submits today's attempt)",
    )
    p_solve.add_argument("--kind", choices=KIND_CHOICES, default="DC",
                         help=KIND_HELP)
    add_solve_options(p_solve, watch=False)
    p_solve.set_defaults(func=cmd_daily_solve)
