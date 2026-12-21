"""Top-level argparse builder (auth/profile here, problems delegated)."""

from __future__ import annotations

import argparse

from ..version import __version__
from .account_cmds import (
    cmd_logout,
    cmd_profile_show,
    cmd_status,
    cmd_whoami,
)
from .auth_cmds import cmd_login
from .context import PROG
from .daily_parser import add_daily_subparser
from .leaderboard_cmds import cmd_leaderboards
from .medals_parser import add_medals_parser
from .problems_parser import add_problems_subparser
from .stats_parser import add_stats_subparser
from .update_cmds import cmd_update


def _add_login_parser(sub) -> None:
    login = sub.add_parser(
        "login", help="authenticate and store credentials in the OS keyring"
    )
    login.add_argument(
        "--user", help="login id, e.g. 123456789012@vec (prompted if omitted)"
    )
    login.add_argument(
        "--password-stdin",
        action="store_true",
        help="read the password from stdin instead of prompting (for scripts). "
        "Never pass a password as an argument.",
    )
    login.add_argument(
        "--no-confirm", action="store_true", help="skip the second password prompt"
    )
    login.add_argument(
        "--debug",
        action="store_true",
        help="on failure, print the request trace (cookie names only, never values)",
    )
    login.set_defaults(func=cmd_login)


def _add_account_parsers(sub) -> None:
    logout = sub.add_parser(
        "logout", help="delete the stored password and cached session"
    )
    logout.set_defaults(func=cmd_logout)

    whoami = sub.add_parser(
        "whoami", help="show the account behind the current session"
    )
    whoami.set_defaults(func=cmd_whoami)

    status = sub.add_parser(
        "status", help="show credential/session storage state"
    )
    status.set_defaults(func=cmd_status)


def _add_profile_parser(sub) -> None:
    profile = sub.add_parser("profile", help="profile commands (default: show)")
    profile_sub = profile.add_subparsers(dest="profile_command")
    show = profile_sub.add_parser(
        "show",
        help="unlock the profile editor gate with the stored password and print it",
    )
    show.add_argument(
        "--ask-password",
        action="store_true",
        help="prompt if no password is stored (needed for one-off runs)",
    )
    show.add_argument("--raw", action="store_true", help="print raw HTML")
    profile.set_defaults(
        func=cmd_profile_show,
        profile_command="show",
        ask_password=False,
        raw=False,
    )


def _add_leaderboards_parser(sub) -> None:
    boards = sub.add_parser(
        "leaderboards",
        help="leaderboard lists (code/MCQ/daily boards, read-only; "
        "test scheduling/joining is out of scope)",
    )
    boards.add_argument(
        "--type", choices=["code", "mcq", "dailychallenge", "dailytest"],
        default="code",
        help="board to show (default: code)",
    )
    boards.add_argument("--page", type=int, default=0, help="0-based page")
    boards.add_argument(
        "--ranking", choices=["all", "recent"], default="all",
        help="ranking scope: all time, or recent (Past 7*24 Hours; daily "
        "boards only; default: all)",
    )
    boards.add_argument(
        "--all", action="store_true", help="fetch every page (~10 posts)"
    )
    boards.add_argument(
        "--rows", type=int, default=100, help="rows per page (default: 100)"
    )
    boards.set_defaults(func=cmd_leaderboards)


def _add_update_parser(sub) -> None:
    update = sub.add_parser(
        "update",
        help="update a standalone-binary install (check/download/rollback)",
    )
    mode = update.add_mutually_exclusive_group()
    mode.add_argument(
        "--check", action="store_true", help="only report whether an update exists"
    )
    mode.add_argument(
        "--rollback",
        action="store_true",
        help="switch back to the previous installed version",
    )
    update.set_defaults(func=cmd_update)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=PROG,
        description="Drive skillrack.com from the terminal (auth layer).",
    )
    parser.add_argument(
        "--version", action="version", version=f"{PROG} {__version__}"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    _add_login_parser(sub)
    _add_account_parsers(sub)
    _add_profile_parser(sub)
    _add_leaderboards_parser(sub)
    add_daily_subparser(sub)
    add_medals_parser(sub)
    _add_update_parser(sub)
    add_problems_subparser(sub)
    add_stats_subparser(sub)
    return parser
