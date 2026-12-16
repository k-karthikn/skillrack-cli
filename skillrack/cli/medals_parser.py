"""`medals` subcommand registration (Team Medals)."""

from __future__ import annotations

from .medals_cmds import cmd_medals


def add_medals_parser(sub) -> None:
    medals = sub.add_parser(
        "medals",
        help="Team Medals (reputation): summary/branches/teams, "
        "student table, first-name filter (read-only)",
    )
    medals.add_argument(
        "--students", action="store_true",
        help="include the student medal table",
    )
    mode = medals.add_mutually_exclusive_group()
    mode.add_argument(
        "--page", type=int, help="0-based student page (with --students)"
    )
    mode.add_argument(
        "--all", action="store_true",
        help="fetch every student page (with --students)"
    )
    medals.add_argument(
        "--rows", type=int, default=50,
        help="rows per student page (default: 50)"
    )
    medals.add_argument(
        "--filter", metavar="TEXT",
        help="filter students by first name (substring, single page)",
    )
    medals.set_defaults(func=cmd_medals)
