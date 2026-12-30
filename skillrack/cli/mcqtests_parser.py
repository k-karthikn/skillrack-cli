"""`mcqtest` subcommand registration (scheduled MCQ tests)."""

from __future__ import annotations

from ..mcqtests import CATEGORIES
from .mcqtests_cmds import cmd_mcqtest_catalogue, cmd_mcqtest_schedule
from .mcqtests_interactive import cmd_mcqtest_interactive


def add_mcqtest_subparser(sub) -> None:
    mcqtest = sub.add_parser(
        "mcqtest",
        help="scheduled MCQ tests: catalogue (read-only); "
        "scheduling and taking require explicit approval",
    )
    mt_sub = mcqtest.add_subparsers(dest="mcqtest_command", required=True)

    p_cat = mt_sub.add_parser(
        "catalogue", help="list MCQ practice tests available to schedule"
    )
    p_cat.add_argument(
        "--category", default="f",
        help=(
            f"category code ({', '.join(CATEGORIES)}) or label "
            "(default: f = Flash Test)"
        ),
    )
    p_cat.add_argument(
        "--page", type=int, help="0-based catalogue page (default: all pages)"
    )
    p_cat.add_argument(
        "--json", action="store_true", help="print raw JSON records"
    )
    p_cat.set_defaults(func=cmd_mcqtest_catalogue)

    p_sched = mt_sub.add_parser(
        "schedule",
        help="schedule an MCQ practice test (state-changing; may use wallet "
        "points; requires --yes)",
    )
    p_sched.add_argument("--category", default="f", help="category code or label")
    p_sched.add_argument(
        "--title", required=True, help="exact test title from `mcqtest catalogue`"
    )
    p_sched.add_argument("--page", type=int, help="0-based catalogue page hint")
    p_sched.add_argument(
        "--yes",
        action="store_true",
        help="confirm scheduling (state-changing / may deduct wallet points)",
    )
    p_sched.set_defaults(func=cmd_mcqtest_schedule)

    p_inter = mt_sub.add_parser(
        "interactive",
        help="interactive MCQ menu (browse/schedule and take scheduled tests)",
    )
    p_inter.set_defaults(func=cmd_mcqtest_interactive)
