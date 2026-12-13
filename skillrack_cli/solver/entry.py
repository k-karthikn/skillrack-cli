"""Editor entry: list -> detail -> captcha submit -> editor page."""

from __future__ import annotations

from collections.abc import Callable

import httpx

from .. import problems
from ..session import find_form_with_field
from .captcha import solve_captcha_png
from .editor import parse_editor
from .models import Editor, SolverError


def open_editor(
    client: httpx.Client,
    level: int,
    category_index: int,
    track_index: int,
    set_index: int,
    problem_index: int | None = None,
    program_id: int | None = None,
    captcha_answer: int | None = None,
    captcha_prompt: Callable[[bytes], int | None] | None = None,
) -> Editor:
    """List -> detail -> captcha submit -> editor. Marks nothing solved."""
    if level == 1:
        raise SolverError(
            "Level 1 tutor solving is not wired yet (browsing works via "
            "problems sets/list/show --level 1); use levels 2-6/100 to solve"
        )
    if (problem_index is None) == (program_id is None):
        raise SolverError("give exactly one of problem_index / program_id")
    try:
        problem, page_view_state = problems.find_problem(
            client, level, category_index, track_index, set_index,
            problem_index=problem_index, program_id=program_id,
        )
    except problems.ProblemsError as exc:
        raise SolverError(str(exc)) from exc
    detail_html = problems.check_response(
        client.post(
            problems.CODE_PROGRAM_PATH,
            data={
                "pcform_SUBMIT": "1",
                "jakarta.faces.ViewState": page_view_state,
                problem.button_id: problem.button_id,
            },
        ),
        f"problem {problem.program_id}",
    )
    detail = problems.parse_problem_detail(detail_html)
    form = find_form_with_field(detail_html, "capval")
    if form is None:
        raise SolverError("detail page has no captcha form")
    answer = captcha_answer
    if answer is None and detail.captcha_png:
        answer = solve_captcha_png(detail.captcha_png)
    if answer is None and captcha_prompt is not None and detail.captcha_png:
        answer = captcha_prompt(detail.captcha_png)
    if answer is None:
        raise SolverError(
            "captcha OCR failed -- pass --captcha <answer> or --captcha-out"
        )
    data = {
        "capval": str(answer),
        "proceedbtn": "",
        "code_SUBMIT": "1",
        "jakarta.faces.ViewState": dict(form.fields)["jakarta.faces.ViewState"],
    }
    editor_html = problems.check_response(
        client.post(form.action or problems.CODE_PROGRAM_PATH, data=data),
        "captcha submit",
    )
    if "Incorrect Captcha" in editor_html:
        raise SolverError("incorrect captcha answer")
    return parse_editor(editor_html)
