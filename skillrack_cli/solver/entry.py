"""Editor entry: list -> detail -> captcha submit -> editor page.

Level 1 uses the tutorial chain (course -> chapter -> lesson gate on
tutorprogram.xhtml); completed chapters land on a summary page with
nothing to solve. The tutor editor is the free-code shape (snippet
submission; Save/Run discovered by label, snapshot poll included).
"""

from __future__ import annotations

from collections.abc import Callable

import httpx

from .. import problems
from ..problems.learn import TUTORPROGRAM_PATH, course_html, parse_chapters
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
    if (problem_index is None) == (program_id is None):
        raise SolverError("give exactly one of problem_index / program_id")
    if level == 1 and parse_chapters(course_html(client, category_index, track_index)):
        return _open_tutor_editor(
            client, category_index, track_index, set_index,
            problem_index, program_id, captcha_answer, captcha_prompt,
        )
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
    return _submit_captcha(
        client, detail_html, detail, captcha_answer, captcha_prompt,
        fallback_path=problems.CODE_PROGRAM_PATH,
    )


def _submit_captcha(
    client: httpx.Client,
    page_html: str,
    detail: problems.ProblemDetail,
    captcha_answer: int | None,
    captcha_prompt: Callable[[bytes], int | None] | None,
    fallback_path: str,
) -> Editor:
    form = find_form_with_field(page_html, "capval")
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
        client.post(form.action or fallback_path, data=data),
        "captcha submit",
    )
    if "Incorrect Captcha" in editor_html:
        raise SolverError("incorrect captcha answer")
    return parse_editor(editor_html)


def _open_tutor_editor(
    client: httpx.Client,
    category_index: int,
    track_index: int,
    set_index: int,
    problem_index: int | None,
    program_id: int | None,
    captcha_answer: int | None,
    captcha_prompt: Callable[[bytes], int | None] | None,
) -> Editor:
    """Level 1: course -> chapter -> lesson gate -> captcha -> editor."""
    if problem_index not in (None, 0):
        raise SolverError("Level 1 lessons are single-unit; use --problem 0")
    chapter, gate_html = problems.open_chapter(
        client, category_index, track_index, set_index
    )
    if "capval" not in gate_html:
        raise SolverError(
            f"chapter already completed (summary view), nothing to solve: "
            f"{chapter.title}"
        )
    detail = problems.parse_problem_detail(gate_html)
    if program_id is not None and detail.program_id not in (None, program_id):
        raise SolverError(
            f"ProgramID {program_id} is not this lesson ({detail.program_id})"
        )
    editor = _submit_captcha(
        client, gate_html, detail, captcha_answer, captcha_prompt,
        fallback_path=TUTORPROGRAM_PATH,
    )
    # Tutor editors must NOT snapshot first: their snappoll post returns
    # viewexpire and poisons the ViewState (browser Save/Run work without
    # it -- verified live 2026-12-14, unlike CODETRACK free editors).
    editor.snapshot_poll = None
    return editor
