"""CLI package: auth layer + read-only problems browsing.

Layout: ``context`` (shared session helpers), ``auth_cmds``,
``account_cmds``, ``problems_cmds`` + ``problem_show_cmd`` (commands),
``problems_parser`` + ``parser`` (argparse), ``main`` (entry point).
"""

from .account_cmds import cmd_profile_show, cmd_status, cmd_whoami
from .auth_cmds import cmd_login, cmd_logout
from .context import PROG, fail
from .main import main
from .parser import build_parser
from .problem_show_cmd import cmd_problems_show
from .problems_cmds import (
    cmd_problems_categories,
    cmd_problems_levels,
    cmd_problems_list,
    cmd_problems_sets,
    cmd_problems_tracks,
)
from .crawl_cmds import cmd_problems_crawl
from .leaderboard_cmds import cmd_leaderboards
from .solved_cmds import cmd_problems_solved
from .stats_cmds import cmd_stats_code, cmd_stats_mcq, cmd_stats_score, cmd_stats_time
from .editor_cmds import cmd_problems_editor
from .solution_cmds import cmd_problems_solution
from .units_cmds import cmd_problems_units
from .solver_cmds import cmd_problems_solve

# Back-compat private aliases (older internal names).
_fail = fail

__all__ = [
    "PROG",
    "build_parser",
    "cmd_leaderboards",
    "cmd_login",
    "cmd_logout",
    "cmd_problems_categories",
    "cmd_problems_levels",
    "cmd_problems_crawl",
    "cmd_problems_list",
    "cmd_problems_sets",
    "cmd_problems_solve",
    "cmd_problems_solved",
    "cmd_problems_solution",
    "cmd_problems_editor",
    "cmd_problems_units",
    "cmd_stats_code",
    "cmd_stats_mcq",
    "cmd_stats_score",
    "cmd_stats_time",
    "cmd_problems_show",
    "cmd_problems_tracks",
    "cmd_profile_show",
    "cmd_status",
    "cmd_whoami",
    "main",
]
