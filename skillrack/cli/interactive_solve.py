"""Interactive solve step: open editor, choose source/blanks, run."""

from __future__ import annotations

from pathlib import Path

import httpx

from .. import problems, solver
from . import ui
from .captcha_prompt import prompt_for_captcha
from .context import fail
from .interactive_shared import _fetch, _print_solutions


def _open_editor(
    client, prompter, solver_module, *, level, category, track, set_index,
    problem_index, program_id,
):
    try:
        # No spinner around open_editor: a failed decode prompt needs a clean
        # terminal for the human answer, and CaptchaRequired is non-fatal.
        return solver_module.open_editor(
            client, level, category, track, set_index,
            problem_index=problem_index, program_id=program_id,
            captcha_prompt=lambda challenge: prompt_for_captcha(
                challenge, prompter=prompter
            ),
        )
    except (solver.SolverError, problems.ProblemsError) as exc:
        print(fail(str(exc)))
        return None


def _select_source(prompter, editor, preset_solution, preset_blanks):
    """Return ``(code, blanks)`` or ``None`` if cancelled/unreadable."""
    rendered = getattr(editor, "solutions", {}) or {}
    if rendered:
        print(f"view solutions available: {', '.join(rendered)}")
        if prompter.confirm("View solution first?"):
            _print_solutions(prompter, rendered)
    path = preset_solution or prompter.text("Solution file path: ").strip()
    if not path:
        print("solve cancelled: no solution file")
        return None
    try:
        content = Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        print(fail(f"cannot read solution file: {exc}"))
        return None
    if editor.kind == "multifib":
        raw = preset_blanks or prompter.text(
            "Blanks (comma-separated, in template order): "
        )
        blanks = [b.strip() for b in raw.split(",") if b.strip()]
        return None, blanks
    return content, None


def solve_interactive(
    client, prompter, solver_module, *, level, category, track, set_index,
    problem_index, program_id, preset_solution, preset_blanks,
) -> None:
    editor = _open_editor(
        client, prompter, solver_module, level=level, category=category,
        track=track, set_index=set_index, problem_index=problem_index,
        program_id=program_id,
    )
    if editor is None:
        return
    langs = ", ".join(option.label for option in editor.languages)
    print(f"editor: {editor.kind} ({langs or 'no language choice'})")
    chosen = _select_source(prompter, editor, preset_solution, preset_blanks)
    if chosen is None:
        return
    code, blanks = chosen
    if not prompter.confirm("Run for real now? A passing run marks it solved."):
        print("solve cancelled")
        return
    try:
        result = _fetch(
            "Running... polling result", solver.run_solution,
            client, editor, code=code, blanks=blanks,
        )
    except (solver.SolverError, problems.ProblemsError, httpx.HTTPError) as exc:
        print(fail(str(exc)))
        return
    ui.print_result(result.text or "(no result text)", result.success)
