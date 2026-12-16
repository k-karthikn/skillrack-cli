"""Captcha gate: decode -> save raw image -> human prompt / CaptchaRequired.

On decode failure the raw PNG is always saved first (``--captcha-out`` exact
path, else ``--captcha-dir`` / ``$SKILLRACK_CAPTCHA_DIR`` / ``captcha-shots``)
so callers can show the user where it is and continue without restarting.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import httpx

from .. import problems
from ..session import find_form_with_field, form_view_state
from .captcha import solve_captcha_png
from .captcha_store import (
    CaptchaChallenge,
    save_captcha_image,
    save_captcha_out,
)
from .editor import parse_editor
from .models import CaptchaRequired, Editor, SolverError

CaptchaPrompt = Callable[[CaptchaChallenge], int | None] | None


def _save_challenge(
    detail: problems.ProblemDetail,
    *,
    captcha_out: str | Path | None,
    captcha_dir: str | Path | None,
) -> CaptchaChallenge:
    png = detail.captcha_png or b""
    if captcha_out:
        saved = save_captcha_out(png, captcha_out)
    else:
        saved = save_captcha_image(
            png, directory=captcha_dir, program_id=detail.program_id
        )
    return CaptchaChallenge(
        png=png, image_path=saved, directory=saved.parent,
        program_id=detail.program_id,
    )


def _resolve_answer(
    detail: problems.ProblemDetail,
    captcha_answer: int | None,
    captcha_prompt: CaptchaPrompt,
    *,
    captcha_out: str | Path | None,
    captcha_dir: str | Path | None,
) -> int:
    answer = captcha_answer
    if answer is None and detail.captcha_png:
        answer = solve_captcha_png(detail.captcha_png)
    if answer is None and detail.captcha_png:
        challenge = _save_challenge(
            detail, captcha_out=captcha_out, captcha_dir=captcha_dir
        )
        if captcha_prompt is not None:
            answer = captcha_prompt(challenge)
        if answer is None:
            raise CaptchaRequired(
                "captcha decode failed; raw image saved to "
                f"{challenge.image_path} (folder: {challenge.directory}) -- "
                "solve it and pass --captcha <answer> (or set captcha_prompt)",
                image_path=challenge.image_path,
                directory=challenge.directory,
                program_id=detail.program_id,
            )
    if answer is None:
        raise SolverError("captcha decode failed -- pass --captcha <answer>")
    return answer


def submit_captcha(
    client: httpx.Client,
    page_html: str,
    detail: problems.ProblemDetail,
    captcha_answer: int | None,
    captcha_prompt: CaptchaPrompt,
    fallback_path: str,
    *,
    captcha_out: str | Path | None = None,
    captcha_dir: str | Path | None = None,
) -> Editor:
    form = find_form_with_field(page_html, "capval")
    if form is None:
        raise SolverError("detail page has no captcha form")
    answer = _resolve_answer(
        detail, captcha_answer, captcha_prompt,
        captcha_out=captcha_out, captcha_dir=captcha_dir,
    )
    data = {
        "capval": str(answer),
        "proceedbtn": "",
        "code_SUBMIT": "1",
        "jakarta.faces.ViewState": form_view_state(form, SolverError),
    }
    editor_html = problems.check_response(
        client.post(form.action or fallback_path, data=data),
        "captcha submit",
    )
    if "Incorrect Captcha" in editor_html:
        raise SolverError("incorrect captcha answer")
    return parse_editor(editor_html)
