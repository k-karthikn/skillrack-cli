"""medals command: Team Medals summary/students/filter (read-only)."""

from __future__ import annotations

import argparse

from .. import medals as medals_pkg
from .context import guarded, own_roll


def print_medals(result, *, students: bool) -> None:
    print(
        medals_pkg.format_medals(
            result, own_roll=own_roll(), include_students=students
        )
    )


def cmd_medals(args: argparse.Namespace) -> int:
    kwargs: dict = {}
    students = bool(args.students) or bool(args.all)
    if args.filter is not None:
        kwargs["filter_text"] = args.filter
    elif students:
        kwargs["students"] = True
        kwargs["rows"] = args.rows
        if args.page is not None:
            kwargs["page"] = args.page
    result, code = guarded(
        lambda c: medals_pkg.fetch_medals(c, **kwargs),
        (medals_pkg.MedalsError,),
    )
    if code:
        return code
    print_medals(result, students=students or args.filter is not None)
    return 0
