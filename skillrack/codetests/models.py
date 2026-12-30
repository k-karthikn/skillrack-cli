"""Scheduled code-test routes, labels, result types and error."""

from __future__ import annotations

from dataclasses import dataclass

from ..solver.models import RunResult

CODE_EXAM_CENTER_PATH = "/faces/candidate/codeexamcenter.xhtml"
CODE_TEST_PATH = "/faces/candidate/codetest.xhtml"

START_TEST_LABEL = "Start Test"
RESUME_TEST_LABEL = "RESUME TEST"
PROCEED_NEXT_LABEL = "Proceed Next"
COMPLETED_TEXT = "You have successfully completed the test."


class CodeTestError(RuntimeError):
    """Scheduled code-test navigation, decoding or evaluation failed."""


@dataclass
class TestInstructions:
    test_id: int | None
    title: str
    time_remaining: str | None
    total_challenges: int | None
    window: str | None
    start_button: str


@dataclass
class Challenge:
    program_id: int | None
    title: str
    statement: str
    time_limit_ms: int | None
    captcha_png: bytes | None
    form_action: str


@dataclass
class ChallengeOutcome:
    program_id: int | None
    title: str
    result: RunResult
