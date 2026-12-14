"""Interactive Programming drill-down: levels -> problem -> optional solve."""

from __future__ import annotations

from pathlib import Path

import httpx

from .. import problems, solver
from ..problems.solved import fetch_solved
from .context import fail


def _pick(prompter, message: str, labels: list[str]) -> int:
    choice = prompter.select(message, choices=[*labels, "Back"])
    if choice == "Back":
        return -1
    return labels.index(choice)


def set_labels(sets, solved_map: dict[str, int]) -> list[str]:
    """Menu labels with status tags: [COMPLETED]/[LEARNING]/[PARTIAL n/m]."""
    labels = []
    for s in sets:
        if s.status:
            labels.append(f"[{s.status.upper()}] {s.title}")
            continue
        count = solved_map.get(s.title)
        if count and s.challenges_count:
            tag = "[COMPLETED]" if count >= s.challenges_count else f"[PARTIAL {count}/{s.challenges_count}]"
            labels.append(f"{tag} {s.title}")
        else:
            labels.append(s.title)
    return labels


def _print_detail(detail) -> None:
    print(f"ProgramID: {detail.program_id}")
    if detail.set_title:
        print(f"Set: {detail.set_title}")
    print(f"Title: {detail.title}")
    if detail.time_limit_ms:
        print(f"Time limit: {detail.time_limit_ms} millisecs")
    print()
    print(detail.statement)


def _solve(
    client, prompter, *, level, category, track, set_index,
    problem_index, program_id, preset_solution, preset_blanks,
) -> None:
    try:
        editor = solver.open_editor(
            client, level, category, track, set_index,
            problem_index=problem_index, program_id=program_id,
        )
    except (solver.SolverError, problems.ProblemsError) as exc:
        print(fail(str(exc)))
        return
    print(f"editor: {editor.kind} "
          f"({', '.join(l.label for l in editor.languages) or 'no language choice'})")
    path = preset_solution or prompter.text("Solution file path: ").strip()
    if not path:
        print("solve cancelled: no solution file")
        return
    try:
        content = Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        print(fail(f"cannot read solution file: {exc}"))
        return
    blanks = None
    code = content
    if editor.kind == "multifib":
        raw = preset_blanks or prompter.text(
            "Blanks (comma-separated, in template order): "
        )
        blanks = [b.strip() for b in raw.split(",") if b.strip()]
        code = None
    if not prompter.confirm("Run for real now? A passing run marks it solved."):
        print("solve cancelled")
        return
    try:
        result = solver.run_solution(
            client, editor, code=code, blanks=blanks
        )
    except (solver.SolverError, problems.ProblemsError, httpx.HTTPError) as exc:
        print(fail(str(exc)))
        return
    print(result.text or "(no result text)")


def programming_flow(client, prompter, preset_solution=None, preset_blanks=None) -> None:
    levels = problems.list_levels(client)
    labels = [f"{lv.label} (lev={lv.lev})" for lv in levels]
    idx = _pick(prompter, "Programming level:", labels)
    if idx < 0:
        return
    level = levels[idx].lev
    categories = problems.list_categories(client, level)
    idx = _pick(prompter, "Category:", [c.title for c in categories])
    if idx < 0:
        return
    category = categories[idx].index
    tracks = problems.list_tracks(client, level, category)
    idx = _pick(prompter, "Track/course:", [t.title for t in tracks])
    if idx < 0:
        return
    track = tracks[idx].index
    sets = problems.list_sets(client, level, category, track)
    solved_map: dict[str, int] = {}
    if level != 1:
        try:
            solved_map = {r.title: r.count for r in fetch_solved(client, "tracks").rows}
        except Exception:
            solved_map = {}
    idx = _pick(prompter, "Set/chapter:", set_labels(sets, solved_map))
    if idx < 0:
        return
    set_index = sets[idx].index

    if level == 1:
        if sets[idx].status == "completed":
            print("[COMPLETED] (summary view)")
        detail = problems.get_problem_detail(
            client, 1, category, track, set_index, problem_index=0
        )
        _print_detail(detail)
        choice = prompter.select(
            "Next:", choices=["Solve (real run)", "Back"]
        )
        if choice.startswith("Solve"):
            _solve(
                client, prompter, level=1, category=category, track=track,
                set_index=set_index, problem_index=0, program_id=None,
                preset_solution=preset_solution, preset_blanks=preset_blanks,
            )
        return

    items = problems.list_problems(client, level, category, track, set_index)
    labels = [f"[{p.program_id}] {p.title}" for p in items]
    idx = _pick(prompter, "Problem:", labels)
    if idx < 0:
        return
    problem = items[idx]
    detail = problems.get_problem_detail(
        client, level, category, track, set_index,
        program_id=problem.program_id,
    )
    _print_detail(detail)
    choice = prompter.select("Next:", choices=["Solve (real run)", "Back"])
    if choice.startswith("Solve"):
        _solve(
            client, prompter, level=level, category=category, track=track,
            set_index=set_index, problem_index=None,
            program_id=problem.program_id,
            preset_solution=preset_solution, preset_blanks=preset_blanks,
        )
