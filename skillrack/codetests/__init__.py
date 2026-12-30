"""Scheduled code tests over httpx (see docs/04-contests-tests.md)."""

from ..scheduled import (
    TEST_HOME_PATH,
    TEST_HOME_POST_PATH,
    ScheduledTest,
    parse_scheduled_tests,
)
from .flow import list_scheduled, open_challenge, solve_test, start_test, take_test
from .models import (
    CODE_EXAM_CENTER_PATH,
    CODE_TEST_PATH,
    COMPLETED_TEXT,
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
from .solutions import DictSolutionProvider, SolutionProvider, as_provider

__all__ = [
    "CODE_EXAM_CENTER_PATH",
    "CODE_TEST_PATH",
    "COMPLETED_TEXT",
    "TEST_HOME_PATH",
    "TEST_HOME_POST_PATH",
    "Challenge",
    "ChallengeOutcome",
    "CodeTestError",
    "DictSolutionProvider",
    "ScheduledTest",
    "SolutionProvider",
    "TestInstructions",
    "as_provider",
    "is_completed",
    "list_scheduled",
    "open_challenge",
    "parse_challenge",
    "parse_instructions",
    "parse_proceed_next",
    "parse_scheduled_tests",
    "solve_test",
    "start_test",
    "take_test",
]
