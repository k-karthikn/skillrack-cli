"""CLI package: auth layer + read-only problems browsing.

Layout: ``context`` (shared session helpers), ``auth_cmds``,
``account_cmds``, ``problems_cmds`` + ``problem_show_cmd`` (commands),
``problems_parser`` + ``parser`` (argparse), ``main`` (entry point).
"""

from .account_cmds import cmd_logout, cmd_profile_show, cmd_status, cmd_whoami
from .auth_cmds import cmd_login
from .codetests_cmds import cmd_codetest_list, cmd_codetest_solve
from .context import PROG
from .crawl_cmds import cmd_problems_crawl
from .daily_cmds import cmd_daily_open, cmd_daily_show, cmd_daily_solve
from .editor_cmds import cmd_problems_editor
from .leaderboard_cmds import cmd_leaderboards
from .main import main
from .mcqtests_cmds import cmd_mcqtest_catalogue, cmd_mcqtest_schedule
from .medals_cmds import cmd_medals
from .parser import build_parser
from .password_cmds import cmd_profile_change_password
from .problem_show_cmd import cmd_problems_show
from .problems_cmds import (
    cmd_problems_categories,
    cmd_problems_levels,
    cmd_problems_list,
    cmd_problems_sets,
    cmd_problems_tracks,
)
from .solution_cmds import cmd_problems_solution
from .solved_cmds import cmd_problems_solved
from .solver_cmds import cmd_problems_solve
from .stats_cmds import cmd_stats_code, cmd_stats_mcq, cmd_stats_score, cmd_stats_time
from .units_cmds import cmd_problems_units

__all__ = [
    "PROG",
    "build_parser",
    "cmd_codetest_list",
    "cmd_codetest_solve",
    "cmd_daily_open",
    "cmd_daily_show",
    "cmd_daily_solve",
    "cmd_leaderboards",
    "cmd_login",
    "cmd_logout",
    "cmd_mcqtest_catalogue",
    "cmd_mcqtest_schedule",
    "cmd_medals",
    "cmd_problems_categories",
    "cmd_problems_crawl",
    "cmd_problems_editor",
    "cmd_problems_levels",
    "cmd_problems_list",
    "cmd_problems_sets",
    "cmd_problems_show",
    "cmd_problems_solution",
    "cmd_problems_solve",
    "cmd_problems_solved",
    "cmd_problems_tracks",
    "cmd_problems_units",
    "cmd_profile_change_password",
    "cmd_profile_show",
    "cmd_stats_code",
    "cmd_stats_mcq",
    "cmd_stats_score",
    "cmd_stats_time",
    "cmd_status",
    "cmd_whoami",
    "main",
]
