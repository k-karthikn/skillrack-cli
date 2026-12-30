"""Top-level argparse builder (auth/profile here, problems delegated)."""

from __future__ import annotations

import argparse

from ..version import __version__
from .account_cmds import cmd_logout, cmd_status, cmd_whoami
from .auth_cmds import cmd_login
from .codetests_parser import add_codetest_subparser
from .context import PROG
from .daily_parser import add_daily_subparser
from .leaderboard_cmds import cmd_leaderboards
from .mcqtests_parser import add_mcqtest_subparser
from .medals_parser import add_medals_parser
from .problems_parser import add_problems_subparser
from .profile_parser import add_profile_subparser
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
    add_profile_subparser(sub)
    _add_leaderboards_parser(sub)
    add_daily_subparser(sub)
    add_codetest_subparser(sub)
    add_mcqtest_subparser(sub)
    add_medals_parser(sub)
    _add_update_parser(sub)
    add_problems_subparser(sub)
    add_stats_subparser(sub)
    return parser
