"""`stats` subcommand registration (mcq/code/score/time)."""

from __future__ import annotations

from .stats_cmds import (
    cmd_stats_code,
    cmd_stats_mcq,
    cmd_stats_score,
    cmd_stats_time,
)


def add_stats_subparser(sub) -> None:
    stats_cmd = sub.add_parser(
        "stats", help="reports: MCQ/code test reports, score snapshot, time analysis"
    )
    stats_sub = stats_cmd.add_subparsers(dest="stats_command", required=True)

    p_mcq = stats_sub.add_parser("mcq", help="scored MCQ exams list (--view N for detail)")
    p_mcq.add_argument("--view", type=int, help="exam row index to open")
    p_mcq.set_defaults(func=cmd_stats_mcq)

    p_code = stats_sub.add_parser("code", help="code test reports (--view N for summary)")
    p_code.add_argument("--view", type=int, help="report row index to open")
    p_code.set_defaults(func=cmd_stats_code)

    p_score = stats_sub.add_parser(
        "score", help="strength/weakness snapshot (never recomputes)"
    )
    p_score.set_defaults(func=cmd_stats_score)

    p_time = stats_sub.add_parser(
        "time", help="most time-consuming MCQ questions"
    )
    p_time.add_argument("--mins", default="1", help="max avg mins threshold (1-5)")
    p_time.add_argument("--secs", default="30", help="max avg secs threshold (5-55)")
    p_time.add_argument("--recent", default="25", help="recent tests to include (5-50)")
    p_time.set_defaults(func=cmd_stats_time)
