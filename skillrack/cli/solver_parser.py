"""`problems solve` subcommand registration."""

from __future__ import annotations

import argparse

from .editor_cmds import cmd_problems_editor
from .solution_cmds import cmd_problems_solution
from .solver_cmds import cmd_problems_solve


def add_solve_subparser(problems_sub) -> None:
    p_solve = problems_sub.add_parser(
        "solve",
        help="open the solver editor and Save/Run a solution "
        "(a successful real run marks the problem solved)",
    )
    p_solve.add_argument("--level", type=int, required=True)
    p_solve.add_argument("--category", type=int, required=True)
    p_solve.add_argument("--track", type=int, required=True)
    p_solve.add_argument(
        "--set", dest="set_index", type=int, required=True, help="set index"
    )
    target = p_solve.add_mutually_exclusive_group(required=True)
    target.add_argument("--problem", type=int, help="problem index within the set")
    target.add_argument("--program-id", type=int, help="ProgramID, e.g. 9862")
    p_solve.add_argument("--file", help="solution source file (free editors)")
    p_solve.add_argument("--code", help="solution source text (free editors)")
    p_solve.add_argument(
        "--blanks", help="comma-separated blank answers (multifib editors)"
    )
    p_solve.add_argument(
        "--blanks-file", help="JSON list of blank answers (multifib editors)"
    )
    p_solve.add_argument("--lang", help="language label or value, e.g. C or 2")
    p_solve.add_argument(
        "--captcha", type=int, help="captcha answer (else auto-decode)"
    )
    p_solve.add_argument(
        "--captcha-out",
        help="save the captcha PNG to this exact path if decoding fails",
    )
    p_solve.add_argument(
        "--captcha-dir",
        help="save the captcha PNG into this folder if decoding fails "
        "(default: $SKILLRACK_CAPTCHA_DIR or captcha-shots)",
    )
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
    p_solve.add_argument("--watch", action="store_true",
                         help="mirror in a headed browser (best-effort)")
    p_solve.add_argument("--watch-dir", default="watch-shots",
                         help="screenshot directory for --watch")
    p_solve.set_defaults(func=cmd_problems_solve)

    p_solution = problems_sub.add_parser(
        "solution",
        help="print the editor's View Solution code (opens editor, "
        "saves/runs nothing)",
    )
    p_solution.add_argument("--level", type=int, required=True)
    p_solution.add_argument("--category", type=int, required=True)
    p_solution.add_argument("--track", type=int, required=True)
    p_solution.add_argument(
        "--set", dest="set_index", type=int, required=True, help="set index"
    )
    sol_target = p_solution.add_mutually_exclusive_group(required=True)
    sol_target.add_argument("--problem", type=int, help="problem index within the set")
    sol_target.add_argument("--program-id", type=int, help="ProgramID, e.g. 7870")
    p_solution.add_argument("--lang", help="solution language: C/Java/Python3/CPP23")
    p_solution.add_argument(
        "--captcha", type=int, help="captcha answer (else auto-decode)"
    )
    p_solution.add_argument("--captcha-out", help="save captcha PNG if needed")
    p_solution.add_argument(
        "--captcha-dir",
        help="folder for the saved captcha PNG if decoding fails "
        "(default: $SKILLRACK_CAPTCHA_DIR or captcha-shots)",
    )
    p_solution.add_argument("--watch", action="store_true",
                            help="mirror in a headed browser (best-effort)")
    p_solution.add_argument("--watch-dir", default="watch-shots")
    p_solution.set_defaults(func=cmd_problems_solution)

    p_editor = problems_sub.add_parser(
        "editor",
        help="open an editor read-only and print kind/languages/initial code "
        "(saves and runs nothing)",
    )
    p_editor.add_argument("--level", type=int, required=True)
    p_editor.add_argument("--category", type=int, required=True)
    p_editor.add_argument("--track", type=int, required=True)
    p_editor.add_argument("--set", dest="set_index", type=int, required=True)
    ed_target = p_editor.add_mutually_exclusive_group(required=True)
    ed_target.add_argument("--problem", type=int)
    ed_target.add_argument("--program-id", type=int)
    p_editor.add_argument("--captcha", type=int)
    p_editor.add_argument("--captcha-out")
    p_editor.add_argument(
        "--captcha-dir",
        help="folder for the saved captcha PNG if decoding fails",
    )
    p_editor.add_argument("--watch", action="store_true",
                          help="mirror in a headed browser (best-effort)")
    p_editor.add_argument("--watch-dir", default="watch-shots")
    p_editor.set_defaults(func=cmd_problems_editor)
