"""Scheduled code-test flow over httpx (Take -> Start -> captcha -> Run).

Generic over any template: solutions come from the caller, the language
is resolved by label from the editor dropdown, and the challenge count
comes from the instructions page. Real Run is the submit for each
challenge; callers must obtain explicit approval before invoking
``solve_test``. Never send ``mp``/``mp1`` OnBlur submits.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path

import httpx

from .. import nav, scheduled, solver
from ..htmltext import html_to_text
from ..partial import parse_pf_ab, partial_updates, viewstate_of_partial
from ..scheduled import TEST_HOME_PATH, TEST_HOME_POST_PATH
from .models import (
    CODE_TEST_PATH,
    Challenge,
    ChallengeOutcome,
    CodeTestError,
    TestInstructions,
)
from .parsers import (
    is_completed,
    parse_challenge,
    parse_instructions,
    parse_proceed_next,
)
from .solutions import as_provider


def list_scheduled(client: httpx.Client):
    """Read-only list of currently scheduled tests on testhome."""
    return scheduled.list_scheduled(client, CodeTestError)


def take_test(
    client: httpx.Client, *, index: int | None = None, ref_id: int | None = None
) -> tuple[TestInstructions, str]:
    """Open an already-scheduled code test's instructions (starts its timer)."""
    home = nav.get_html(client, TEST_HOME_PATH, "tests home", CodeTestError)
    chosen = scheduled.pick_scheduled(
        scheduled.parse_scheduled_tests(home),
        index=index,
        ref_id=ref_id,
        error=CodeTestError,
    )
    html = scheduled.take_scheduled(client, home, chosen, error=CodeTestError)
    return parse_instructions(html), html


def start_test(client: httpx.Client, instructions: TestInstructions, html: str) -> str:
    """Submit Start Test; returns the first challenge landing page."""
    return nav.post_button(
        client,
        html,
        instructions.start_button,
        TEST_HOME_POST_PATH,
        "start test",
        CodeTestError,
    )


def _open_editor(
    client: httpx.Client,
    landing_html: str,
    challenge: Challenge,
    captcha_answer: int | None = None,
    captcha_prompt: solver.captcha_entry.CaptchaPrompt = None,
    *,
    captcha_out: str | Path | None = None,
    captcha_dir: str | Path | None = None,
):
    return solver.captcha_entry.submit_captcha_for(
        client,
        landing_html,
        program_id=challenge.program_id,
        captcha_png=challenge.captcha_png,
        captcha_answer=captcha_answer,
        captcha_prompt=captcha_prompt,
        fallback_path=challenge.form_action or CODE_TEST_PATH,
        captcha_out=captcha_out,
        captcha_dir=captcha_dir,
    )


def open_challenge(
    client: httpx.Client,
    landing_html: str,
    captcha_answer: int | None = None,
    captcha_prompt: solver.captcha_entry.CaptchaPrompt = None,
    *,
    captcha_out: str | Path | None = None,
    captcha_dir: str | Path | None = None,
) -> tuple:
    """Solve the captcha gate and return (Challenge, Editor)."""
    challenge = parse_challenge(landing_html)
    editor = _open_editor(
        client,
        landing_html,
        challenge,
        captcha_answer,
        captcha_prompt,
        captcha_out=captcha_out,
        captcha_dir=captcha_dir,
    )
    return challenge, editor


def _proceed_html(client: httpx.Client, editor, fragment: str) -> str:
    button_id, onclick = parse_proceed_next(fragment)
    if button_id is None:
        raise CodeTestError("run response has no Proceed Next button")
    data = solver.payload.form_values(editor, {button_id: button_id})
    action = parse_pf_ab(onclick)
    if action is not None:
        data.update(action.ajax_fields())
    xml_text = nav.check_response(
        client.post(editor.action or CODE_TEST_PATH, data=data),
        "proceed next",
        CodeTestError,
    )
    if action is None:
        return xml_text
    editor.view_state = viewstate_of_partial(xml_text, editor.view_state)
    return "\n".join(partial_updates(xml_text).values())


def _language_value(editor, language: str) -> str:
    try:
        return solver.resolve_language(editor, language)
    except solver.SolverError as exc:
        raise CodeTestError(str(exc)) from exc


def solve_test(
    client: httpx.Client,
    *,
    index: int | None = None,
    ref_id: int | None = None,
    language: str = "Python3",
    solutions=None,
    captcha_answer: int | None = None,
    captcha_prompt: solver.captcha_entry.CaptchaPrompt = None,
    captcha_out: str | Path | None = None,
    captcha_dir: str | Path | None = None,
    timeout_s: float = 180.0,
    sleep: Callable[[float], None] = time.sleep,
) -> list[ChallengeOutcome]:
    """Solve every challenge of an already-scheduled code test.

    ``solutions`` is a ``{ProgramID: code}`` mapping, a callable, or a
    provider object -- the library ships none. At least one solution
    must be supplied: without one the test is never taken (the
    challenge ProgramIDs are only known after the test starts). An
    unknown ProgramID fails before its captcha is submitted.
    """
    if not solutions:
        raise CodeTestError(
            "no solutions supplied -- pass a {ProgramID: code} mapping, "
            "a callable, or an object with solution_for(program_id)"
        )
    try:
        provider = as_provider(solutions)
    except TypeError as exc:
        raise CodeTestError(str(exc)) from exc
    instructions, html = take_test(client, index=index, ref_id=ref_id)
    total = instructions.total_challenges
    if not total:
        raise CodeTestError("instructions page has no challenge count")
    html = start_test(client, instructions, html)
    outcomes: list[ChallengeOutcome] = []
    for step in range(total):
        if is_completed(html_to_text(html)):
            return outcomes
        challenge = parse_challenge(html)
        code = provider.solution_for(challenge.program_id)
        if code is None:
            raise CodeTestError(
                f"no solution for ProgramID {challenge.program_id} "
                f"({challenge.title}) -- supply one via solutions= / "
                "--solutions-file"
            )
        editor = _open_editor(
            client,
            html,
            challenge,
            captcha_answer if step == 0 else None,
            captcha_prompt,
            captcha_out=captcha_out,
            captcha_dir=captcha_dir,
        )
        lang_value = _language_value(editor, language)
        solver.save_solution(client, editor, code, lang_value)
        result = solver.run_solution(
            client,
            editor,
            code=code,
            language=lang_value,
            timeout_s=timeout_s,
            sleep=sleep,
        )
        if not result.success:
            raise CodeTestError(
                f"ProgramID {challenge.program_id} failed: {result.text}"
            )
        outcomes.append(
            ChallengeOutcome(
                program_id=challenge.program_id,
                title=challenge.title,
                result=result,
            )
        )
        progress = result.updates.get("progresspanel", "")
        if is_completed(progress):
            return outcomes
        html = _proceed_html(client, editor, progress)
        if is_completed(html_to_text(html)):
            return outcomes
    raise CodeTestError(f"test did not finish after {total} challenges")
