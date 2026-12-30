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

CAPTCHA_FIELD = "capval"
CAPTCHA_SUBMIT = "proceedbtn"


def _save_challenge(
    program_id: int | None,
    png: bytes,
    *,
    captcha_out: str | Path | None,
    captcha_dir: str | Path | None,
) -> CaptchaChallenge:
    if captcha_out:
        saved = save_captcha_out(png, captcha_out)
    else:
        saved = save_captcha_image(png, directory=captcha_dir, program_id=program_id)
    return CaptchaChallenge(
        png=png, image_path=saved, directory=saved.parent, program_id=program_id
    )


def _resolve_answer(
    program_id: int | None,
    png: bytes | None,
    captcha_answer: int | None,
    captcha_prompt: CaptchaPrompt,
    *,
    captcha_out: str | Path | None,
    captcha_dir: str | Path | None,
) -> int:
    answer = captcha_answer
    if answer is None and png:
        answer = solve_captcha_png(png)
    if answer is None and png:
        challenge = _save_challenge(
            program_id, png, captcha_out=captcha_out, captcha_dir=captcha_dir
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
                program_id=program_id,
            )
    if answer is None:
        raise SolverError("captcha decode failed -- pass --captcha <answer>")
    return answer


def submit_captcha_for(
    client: httpx.Client,
    page_html: str,
    *,
    program_id: int | None,
    captcha_png: bytes | None,
    captcha_answer: int | None = None,
    captcha_prompt: CaptchaPrompt = None,
    fallback_path: str = "",
    captcha_out: str | Path | None = None,
    captcha_dir: str | Path | None = None,
) -> Editor:
    """Submit any page's captcha gate (names discovered in its form)."""
    form = find_form_with_field(page_html, CAPTCHA_FIELD)
    if form is None:
        raise SolverError("detail page has no captcha form")
    answer = _resolve_answer(
        program_id,
        captcha_png,
        captcha_answer,
        captcha_prompt,
        captcha_out=captcha_out,
        captcha_dir=captcha_dir,
    )
    marker = next(
        (n for n in form.field_names() if n.endswith("_SUBMIT")), "code_SUBMIT"
    )
    data = {
        CAPTCHA_FIELD: str(answer),
        CAPTCHA_SUBMIT: "",
        marker: "1",
        "jakarta.faces.ViewState": form_view_state(form, SolverError),
    }
    editor_html = problems.check_response(
        client.post(form.action or fallback_path, data=data),
        "captcha submit",
    )
    if "Incorrect Captcha" in editor_html:
        raise SolverError("incorrect captcha answer")
    return parse_editor(editor_html)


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
    return submit_captcha_for(
        client,
        page_html,
        program_id=detail.program_id,
        captcha_png=detail.captcha_png,
        captcha_answer=captcha_answer,
        captcha_prompt=captcha_prompt,
        fallback_path=fallback_path,
        captcha_out=captcha_out,
        captcha_dir=captcha_dir,
    )
