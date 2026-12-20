"""Daily Challenge/Test routes, errors and parsed program."""

from __future__ import annotations

from dataclasses import dataclass

from ..problems.models import ProblemDetail

DAILY_PATH = "/faces/candidate/dailychallenge.xhtml"
DAILY_KINDS = {"DC": "Daily Challenge", "DT": "Daily Test"}


class DailyError(RuntimeError):
    """Daily Challenge/Test fetch or parse failed."""


class DailyNotEligible(DailyError):
    """Account is below the site's solved-programs threshold."""

    def __init__(self, required: int, solved: int) -> None:
        self.required = required
        self.solved = solved
        super().__init__(
            f"not eligible for the daily challenge/test: solved {solved}/"
            f"{required} programs required"
        )


class DailyCompleted(DailyError):
    """Today's daily challenge/test was already completed on this account."""

    def __init__(self, kind: str = "DC") -> None:
        self.kind = kind
        super().__init__(
            f"already completed today's daily challenge/test ({kind})"
        )


@dataclass
class DailyProgram:
    kind: str
    label: str
    detail: ProblemDetail | None = None
    completed: bool = False

    @property
    def program_id(self) -> int | None:
        return self.detail.program_id if self.detail else None

    @property
    def title(self) -> str:
        return self.detail.title if self.detail else ""

    @property
    def statement(self) -> str:
        return self.detail.statement if self.detail else ""

    @property
    def time_limit_ms(self) -> int | None:
        return self.detail.time_limit_ms if self.detail else None

    @property
    def captcha_present(self) -> bool:
        return self.detail.captcha_present if self.detail else False

    @property
    def captcha_png(self) -> bytes | None:
        return self.detail.captcha_png if self.detail else None
