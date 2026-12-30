"""Profile subcommand parser (`profile show`, `profile change-password`)."""

from __future__ import annotations

from .account_cmds import cmd_profile_show
from .password_cmds import cmd_profile_change_password


def add_profile_subparser(sub) -> None:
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
    change = profile_sub.add_parser(
        "change-password",
        help="change the account password (unlocks the profile gate first)",
    )
    change.add_argument(
        "--ask-password",
        action="store_true",
        help="prompt for the current password if none is stored",
    )
    change.add_argument(
        "--yes",
        action="store_true",
        help="confirm: this changes the account password on the site",
    )
    change.set_defaults(
        func=cmd_profile_change_password,
        profile_command="change-password",
        ask_password=False,
        yes=False,
    )
    profile.set_defaults(
        func=cmd_profile_show,
        profile_command="show",
        ask_password=False,
        raw=False,
    )
