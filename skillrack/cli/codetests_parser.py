"""`codetest` subcommand registration (scheduled code tests)."""

from __future__ import annotations

from .codetests_cmds import cmd_codetest_list, cmd_codetest_solve
from .solver_parser import add_captcha_save


def add_codetest_subparser(sub) -> None:
    codetest = sub.add_parser(
        "codetest",
        help="scheduled code tests: list (read-only) and solve "
        "(httpx only; joining/solving requires --yes)",
    )
    ct_sub = codetest.add_subparsers(dest="codetest_command", required=True)

    p_list = ct_sub.add_parser(
        "list", help="list currently scheduled tests (read-only)"
    )
    p_list.set_defaults(func=cmd_codetest_list)

    p_solve = ct_sub.add_parser(
        "solve",
        help="take an already-scheduled code test and solve all challenges "
        "via ProgramID-dispatched solutions (a passing Run submits each one)",
    )
    target = p_solve.add_mutually_exclusive_group()
    target.add_argument(
        "--index", type=int, help="scheduled test row index (default: 0)"
    )
    target.add_argument(
        "--ref", type=int, help="scheduled test instance id from the title"
    )
    p_solve.add_argument(
        "--lang",
        default="Python3",
        help="editor language label or value (default: Python3)",
    )
    p_solve.add_argument(
        "--solutions-file",
        help="JSON file mapping ProgramID (string key) to source code; "
        "the library ships no built-in solutions",
    )
    p_solve.add_argument(
        "--captcha", type=int, help="captcha answer for the first challenge"
    )
    add_captcha_save(p_solve)
    p_solve.add_argument(
        "--timeout", type=int, default=180, help="run poll timeout seconds"
    )
    p_solve.add_argument(
        "--yes",
        action="store_true",
        help="confirm starting the scheduled test and submitting real runs",
    )
    p_solve.set_defaults(func=cmd_codetest_solve)
