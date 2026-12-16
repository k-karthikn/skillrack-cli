"""Interactive Programming drill-down: levels -> problem -> solve."""
from __future__ import annotations

from pathlib import Path

import httpx

from .. import problems, solver
from ..problems.solved import fetch_solved
from . import ui
from .captcha_prompt import prompt_for_captcha
from .context import fail

def _pick(prompter, message: str, labels: list[str]) -> int:
    choice = prompter.fuzzy(message, choices=[*labels, "Back"])
    if choice == "Back" or choice not in labels:
        return -1  # fuzzy no-match returns None -- treat as Back, never crash
    return labels.index(choice)

def set_labels(sets, solved_map: dict[str, int]) -> list[str]:
    labels = []
    for s in sets:
        count = solved_map.get(s.title)
        if s.status:
            tag = f"[{s.status.upper()}] "
        elif count and s.challenges_count:
            tag = "[COMPLETED] " if count >= s.challenges_count else f"[PARTIAL {count}/{s.challenges_count}] "
        else:
            tag = ""
        labels.append(f"{tag}{s.title}")
    return labels

def _print_detail(detail) -> None:
    ui.print_statement(detail)

def _print_solutions(prompter, solutions: dict) -> None:
    """Show View Solution code; pick a language first when several exist."""
    labels = list(solutions)
    if len(labels) > 1:
        choice = prompter.select("Solution language:",
                                  choices=[*labels, "All languages"])
        if choice in solutions:
            labels = [choice]
    for label in labels:
        print(f"--- {label} ---")
        print(solutions[label])
def _fetch(message, fn, *args, **kwargs):
    with ui.spinner(message):
        return fn(*args, **kwargs)
def _solve(
    client, prompter, *, level, category, track, set_index,
    problem_index, program_id, preset_solution, preset_blanks,
) -> None:
    try:
        # No spinner around open_editor: a failed decode prompt needs a clean
        # terminal for the human answer, and CaptchaRequired is non-fatal.
        editor = solver.open_editor(
            client, level, category, track, set_index,
            problem_index=problem_index, program_id=program_id,
            captcha_prompt=lambda challenge: prompt_for_captcha(
                challenge, prompter=prompter
            ),
        )
    except (solver.SolverError, problems.ProblemsError) as exc:
        print(fail(str(exc)))
        return
    langs = ", ".join(l.label for l in editor.languages) or "no language choice"
    print(f"editor: {editor.kind} ({langs})")
    rendered = getattr(editor, "solutions", {}) or {}
    if rendered:
        print(f"view solutions available: {', '.join(rendered)}")
        if prompter.confirm("View solution first?"):
            _print_solutions(prompter, rendered)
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
        raw = preset_blanks or prompter.text("Blanks (comma-separated, in template order): ")
        blanks = [b.strip() for b in raw.split(",") if b.strip()]
        code = None
    if not prompter.confirm("Run for real now? A passing run marks it solved."):
        print("solve cancelled")
        return
    try:
        result = _fetch('Running... polling result', solver.run_solution, client, editor, code=code, blanks=blanks)
    except (solver.SolverError, problems.ProblemsError, httpx.HTTPError) as exc:
        print(fail(str(exc)))
        return
    ui.print_result(result.text or "(no result text)", result.success)

def programming_flow(client, prompter, preset_solution=None, preset_blanks=None) -> None:
    levels = _fetch('Loading levels...', problems.list_levels, client)
    labels = [f"{lv.label} (lev={lv.lev})" for lv in levels]
    idx = _pick(prompter, "Programming level:", labels)
    if idx < 0:
        return
    level = levels[idx].lev
    categories = _fetch('Loading categories...', problems.list_categories, client, level)
    idx = _pick(prompter, "Category:", [c.title for c in categories])
    if idx < 0:
        return
    category = categories[idx].index
    tracks = _fetch('Loading tracks...', problems.list_tracks, client, level, category)
    idx = _pick(prompter, "Track/course:", [t.title for t in tracks])
    if idx < 0:
        return
    track = tracks[idx].index
    sets = _fetch('Loading sets...', problems.list_sets, client, level, category, track)
    solved_map: dict[str, int] = {}
    if level != 1:
        try:
            solved_map = {r.title: r.count for r in _fetch('Loading solved counts...', fetch_solved, client, "tracks").rows}
        except Exception:
            solved_map = {}
    idx = _pick(prompter, "Set/chapter:", set_labels(sets, solved_map))
    if idx < 0:
        return
    set_index = sets[idx].index
    if level == 1 and sets[idx].status:
        if sets[idx].status == "completed":
            print("[COMPLETED] (summary view)")
        detail = _fetch('Loading lesson...', problems.get_problem_detail, client, 1, category, track, set_index, problem_index=0)
        _print_detail(detail)
        choice = prompter.select("Next:", choices=["Solve (real run)", "Back"])
        if choice.startswith("Solve"):
            _solve(client, prompter, level=1, category=category, track=track, set_index=set_index,
                   problem_index=0, program_id=None, preset_solution=preset_solution,
                   preset_blanks=preset_blanks)
        return
    items = _fetch('Loading problems...', problems.list_problems, client, level, category, track, set_index)
    labels = [f"[{p.program_id}] {p.title}" for p in items]
    idx = _pick(prompter, "Problem:", labels)
    if idx < 0:
        return
    problem = items[idx]
    detail = _fetch('Loading problem...', problems.get_problem_detail, client, level, category, track, set_index, program_id=problem.program_id)
    _print_detail(detail)
    choice = prompter.select("Next:", choices=["Solve (real run)", "Back"])
    if choice.startswith("Solve"):
        _solve(client, prompter, level=level, category=category, track=track, set_index=set_index,
               problem_index=None, program_id=problem.program_id, preset_solution=preset_solution,
               preset_blanks=preset_blanks)
