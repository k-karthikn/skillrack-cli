"""`problems solve/solution/editor` subcommand registration."""

from __future__ import annotations

import argparse

from .editor_cmds import cmd_problems_editor
from .solution_cmds import cmd_problems_solution
from .solver_cmds import cmd_problems_solve

CAPTCHA_OUT_HELP = "save the captcha PNG to this exact path if decoding fails"
CAPTCHA_DIR_HELP = (
    "folder for the saved captcha PNG if decoding fails "
    "(default: $SKILLRACK_CAPTCHA_DIR or captcha-shots)"
)


def _add_target(parser: argparse.ArgumentParser, program_id_help: str) -> None:
    parser.add_argument("--level", type=int, required=True)
    parser.add_argument("--category", type=int, required=True)
    parser.add_argument("--track", type=int, required=True)
    parser.add_argument(
        "--set", dest="set_index", type=int, required=True, help="set index"
    )
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--problem", type=int, help="problem index within the set")
    target.add_argument("--program-id", type=int, help=program_id_help)


def add_captcha_save(parser: argparse.ArgumentParser) -> None:
    """Fallback image location options (shared by every captcha-gated command)."""
    parser.add_argument("--captcha-out", help=CAPTCHA_OUT_HELP)
    parser.add_argument("--captcha-dir", help=CAPTCHA_DIR_HELP)


def add_captcha(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--captcha", type=int, help="captcha answer (else auto-decode)")
    add_captcha_save(parser)


def add_watch(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--watch", action="store_true", help="mirror in a headed browser (best-effort)"
    )
    parser.add_argument(
        "--watch-dir", default="watch-shots", help="screenshot directory for --watch"
    )


def add_solve_options(p_solve, *, watch: bool = True) -> None:
    p_solve.add_argument("--file", help="solution source file (free editors)")
    p_solve.add_argument("--code", help="solution source text (free editors)")
    p_solve.add_argument(
        "--blanks", help="comma-separated blank answers (multifib editors)"
    )
    p_solve.add_argument(
        "--blanks-file", help="JSON list of blank answers (multifib editors)"
    )
    p_solve.add_argument("--lang", help="language label or value, e.g. C or 2")
    add_captcha(p_solve)
    p_solve.add_argument("--custom-input", help="custom test input text")
    p_solve.add_argument("--custom-input-file", help="custom test input file")
    p_solve.add_argument("--custom-expected", help="custom expected output text")
    p_solve.add_argument("--custom-expected-file", help="custom expected output file")
    p_solve.add_argument(
        "--save-only", action="store_true", help="Save without running"
    )
    p_solve.add_argument(
        "--timeout", type=int, default=180, help="run poll timeout seconds"
    )
    if watch:
        add_watch(p_solve)


def add_solve_subparser(problems_sub) -> None:
    p_solve = problems_sub.add_parser(
        "solve",
        help="open the solver editor and Save/Run a solution "
        "(a successful real run marks the problem solved)",
    )
    _add_target(p_solve, "ProgramID, e.g. 9862")
    add_solve_options(p_solve)
    p_solve.set_defaults(func=cmd_problems_solve)

    p_solution = problems_sub.add_parser(
        "solution",
        help="print the editor's View Solution code (opens editor, "
        "saves/runs nothing)",
    )
    _add_target(p_solution, "ProgramID, e.g. 7870")
    p_solution.add_argument(
        "--lang", help="solution language: C/Java/Python3/CPP23"
    )
    add_captcha(p_solution)
    add_watch(p_solution)
    p_solution.set_defaults(func=cmd_problems_solution)

    p_editor = problems_sub.add_parser(
        "editor",
        help="open an editor read-only and print kind/languages/initial code "
        "(saves and runs nothing)",
    )
    _add_target(p_editor, "ProgramID, e.g. 9862")
    add_captcha(p_editor)
    add_watch(p_editor)
    p_editor.set_defaults(func=cmd_problems_editor)
