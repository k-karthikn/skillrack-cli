"""`problems` subcommand parser registration."""

from __future__ import annotations

import argparse

from .crawl_cmds import cmd_problems_crawl
from .problem_show_cmd import cmd_problems_show
from .problems_cmds import (
    cmd_problems_categories,
    cmd_problems_levels,
    cmd_problems_list,
    cmd_problems_sets,
    cmd_problems_tracks,
)
from .solved_cmds import cmd_problems_solved
from .solver_parser import add_solve_subparser
from .units_cmds import cmd_problems_units


def _path_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--level", type=int, required=True)
    parser.add_argument("--category", type=int, required=True)
    parser.add_argument("--track", type=int, required=True)
    parser.add_argument(
        "--set", dest="set_index", type=int, required=True, help="set index"
    )


def _add_browse_parsers(problems_sub) -> None:
    p_levels = problems_sub.add_parser("levels", help="list programming levels")
    p_levels.set_defaults(func=cmd_problems_levels)

    p_categories = problems_sub.add_parser(
        "categories", help="list categories in a level"
    )
    p_categories.add_argument(
        "--level", type=int, required=True, help="level (1-6)"
    )
    p_categories.set_defaults(func=cmd_problems_categories)

    p_tracks = problems_sub.add_parser("tracks", help="list tracks in a category")
    p_tracks.add_argument("--level", type=int, required=True)
    p_tracks.add_argument(
        "--category", type=int, required=True, help="category index"
    )
    p_tracks.set_defaults(func=cmd_problems_tracks)

    p_sets = problems_sub.add_parser("sets", help="list program sets in a track")
    p_sets.add_argument("--level", type=int, required=True)
    p_sets.add_argument("--category", type=int, required=True)
    p_sets.add_argument("--track", type=int, required=True)
    p_sets.set_defaults(func=cmd_problems_sets)


def _add_list_parser(problems_sub) -> None:
    p_list = problems_sub.add_parser("list", help="list problems in a set")
    _path_args(p_list)
    p_list.add_argument(
        "--page", type=int, default=None,
        help="0-based page number (default: all pages)",
    )
    p_list.set_defaults(func=cmd_problems_list)


def _add_show_parser(problems_sub) -> None:
    p_show = problems_sub.add_parser(
        "show", help="show a problem detail page (statement + captcha)"
    )
    _path_args(p_show)
    show_target = p_show.add_mutually_exclusive_group(required=True)
    show_target.add_argument(
        "--problem", type=int, help="problem index within the set list"
    )
    show_target.add_argument("--program-id", type=int, help="ProgramID, e.g. 9866")
    p_show.add_argument(
        "--captcha-out",
        help="save the captcha PNG to this exact path",
    )
    p_show.add_argument(
        "--captcha-dir",
        help="save the captcha PNG into this folder (default: captcha-shots)",
    )
    p_show.add_argument("--watch", action="store_true",
                        help="mirror in a headed browser (best-effort)")
    p_show.add_argument("--watch-dir", default="watch-shots")
    p_show.set_defaults(func=cmd_problems_show)


def _add_crawl_parser(problems_sub) -> None:
    p_crawl = problems_sub.add_parser(
        "crawl",
        help="crawl the catalogue (levels->...->problems, all pages) to JSON",
    )
    p_crawl.add_argument(
        "--level", type=int, action="append",
        help="level to crawl, repeatable (default: 2,3,4,5,6)",
    )
    p_crawl.add_argument("--out", required=True, help="output JSON path")
    p_crawl.add_argument("--max-sets", type=int, help="stop after N sets")
    p_crawl.add_argument("--max-problems", type=int, help="stop after N problems")
    p_crawl.add_argument(
        "--force", action="store_true", help="ignore the catalogue cache"
    )
    p_crawl.set_defaults(func=cmd_problems_crawl)


def _add_solved_units_parsers(problems_sub) -> None:
    p_solved = problems_sub.add_parser(
        "solved",
        help="View Solved counts (read-only; never enables pending programs)",
    )
    p_solved.add_argument(
        "--type",
        choices=["tracks", "tutorials", "tests"],
        default="tracks",
        help="solved list kind (default: tracks)",
    )
    p_solved.set_defaults(func=cmd_problems_solved)

    p_units = problems_sub.add_parser(
        "units",
        help="harvest a completed Level 1 chapter: every unit + solution code",
    )
    p_units.add_argument("--category", type=int, required=True)
    p_units.add_argument("--track", type=int, required=True)
    p_units.add_argument("--set", dest="set_index", type=int, required=True,
                         help="chapter index")
    p_units.add_argument("--statement", action="store_true",
                         help="also print each unit's statement excerpt")
    p_units.set_defaults(func=cmd_problems_units)


def add_problems_subparser(sub) -> None:
    problems_cmd = sub.add_parser(
        "problems",
        help="read-only problem browsing: levels -> categories -> tracks -> "
        "sets -> list -> detail, solver entry (captcha -> editor -> Save/Run)",
    )
    problems_sub = problems_cmd.add_subparsers(
        dest="problems_command", required=True
    )
    _add_browse_parsers(problems_sub)
    _add_list_parser(problems_sub)
    _add_show_parser(problems_sub)
    _add_crawl_parser(problems_sub)
    _add_solved_units_parsers(problems_sub)
    add_solve_subparser(problems_sub)
