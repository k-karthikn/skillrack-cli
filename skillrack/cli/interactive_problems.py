"""Interactive Programming drill-down: levels -> problem -> solve."""

from __future__ import annotations

import sys

import httpx

from .. import problems, solver
from ..problems.solved import fetch_solved
from .interactive_shared import (
    _fetch,
    _pick,
    _print_detail,
    set_labels,
)
from .interactive_solve import solve_interactive

SOLVED_ERRORS = (problems.ProblemsError, httpx.HTTPError, RuntimeError, ValueError)


def _solve(
    client, prompter, *, level, category, track, set_index,
    problem_index, program_id, preset_solution, preset_blanks,
) -> None:
    solve_interactive(
        client, prompter, solver, level=level, category=category, track=track,
        set_index=set_index, problem_index=problem_index,
        program_id=program_id, preset_solution=preset_solution,
        preset_blanks=preset_blanks,
    )


def _load_solved_map(client, level: int) -> dict[str, int]:
    if level == 1:
        return {}
    try:
        solved = _fetch("Loading solved counts...", fetch_solved, client, "tracks")
        return {row.title: row.count for row in solved.rows}
    except SOLVED_ERRORS as exc:
        print(f"warning: solved counts unavailable: {exc}", file=sys.stderr)
        return {}


def _lesson_flow(
    client, prompter, *, category, track, set_index, program_set,
    preset_solution, preset_blanks,
) -> None:
    completed = program_set.status == "completed"
    if completed:
        print("[COMPLETED] (summary view)")
    detail = _fetch(
        "Loading lesson...", problems.get_problem_detail,
        client, 1, category, track, set_index, problem_index=0,
    )
    _print_detail(detail)
    choices = ["Back"] if completed else ["Solve (real run)", "Back"]
    choice = prompter.select("Next:", choices=choices)
    if choice.startswith("Solve"):
        _solve(
            client, prompter, level=1, category=category, track=track,
            set_index=set_index, problem_index=0, program_id=None,
            preset_solution=preset_solution, preset_blanks=preset_blanks,
        )


def _problem_flow(
    client, prompter, *, level, category, track, set_index,
    preset_solution, preset_blanks,
) -> None:
    items = _fetch(
        "Loading problems...", problems.list_problems_cached,
        client, level, category, track, set_index,
    )
    labels = [f"[{item.program_id}] {item.title}" for item in items]
    idx = _pick(prompter, "Problem:", labels)
    if idx < 0:
        return
    problem = items[idx]
    detail = _fetch(
        "Loading problem...", problems.get_problem_detail,
        client, level, category, track, set_index,
        program_id=problem.program_id,
    )
    _print_detail(detail)
    choice = prompter.select("Next:", choices=["Solve (real run)", "Back"])
    if choice.startswith("Solve"):
        _solve(
            client, prompter, level=level, category=category, track=track,
            set_index=set_index, problem_index=None,
            program_id=problem.program_id, preset_solution=preset_solution,
            preset_blanks=preset_blanks,
        )


def programming_flow(client, prompter, preset_solution=None,
                     preset_blanks=None) -> None:
    levels = _fetch("Loading levels...", problems.list_levels, client)
    labels = [f"{level.label} (lev={level.lev})" for level in levels]
    idx = _pick(prompter, "Programming level:", labels)
    if idx < 0:
        return
    level = levels[idx].lev
    categories = _fetch("Loading categories...", problems.list_categories, client, level)
    idx = _pick(prompter, "Category:", [c.title for c in categories])
    if idx < 0:
        return
    category = categories[idx].index
    tracks = _fetch("Loading tracks...", problems.list_tracks, client, level, category)
    idx = _pick(prompter, "Track/course:", [t.title for t in tracks])
    if idx < 0:
        return
    track = tracks[idx].index
    sets = _fetch("Loading sets...", problems.list_sets, client, level, category, track)
    solved_map = _load_solved_map(client, level)
    idx = _pick(prompter, "Set/chapter:", set_labels(sets, solved_map))
    if idx < 0:
        return
    program_set = sets[idx]
    set_index = program_set.index
    if level == 1 and program_set.status:
        _lesson_flow(
            client, prompter, category=category, track=track,
            set_index=set_index, program_set=program_set,
            preset_solution=preset_solution, preset_blanks=preset_blanks,
        )
        return
    _problem_flow(
        client, prompter, level=level, category=category, track=track,
        set_index=set_index, preset_solution=preset_solution,
        preset_blanks=preset_blanks,
    )
