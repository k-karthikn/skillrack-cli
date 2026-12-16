"""Solver result types and run-result markers."""

from __future__ import annotations

from dataclasses import dataclass, field


class SolverError(RuntimeError):
    """Solver navigation/execution failed."""


class CaptchaRequired(SolverError):
    """Captcha decoding failed; the raw image was saved for a human answer.

    The caller can show ``image_path`` / ``directory``, then retry with
    ``captcha_answer=<answer>`` (or pass a ``captcha_prompt`` callback) --
    the surrounding loop/process does not need to exit.
    """

    def __init__(
        self,
        message: str,
        *,
        image_path,
        directory,
        program_id: int | None = None,
    ) -> None:
        super().__init__(message)
        self.image_path = image_path
        self.directory = directory
        self.program_id = program_id


# Re-exported for back-compat; canonical definition in skillrack.partial.
from ..partial import TERMINAL_MARKERS  # noqa: E402,F401


@dataclass
class Language:
    value: str
    label: str


@dataclass
class Editor:
    kind: str  # "free" (txtCode/Ace) | "multifib" (fill-in-the-blanks)
    view_state: str
    action: str
    languages: list[Language] = field(default_factory=list)
    selected_language: str | None = None
    code_field: str | None = None  # free editors: txtCode textarea name
    initial_code: str = ""  # free: template; multifib: template with {0}..{n}
    blank_fields: list[str] = field(default_factory=list)
    save_button: str | None = None
    run_button: str | None = None
    custom_toggle: str | None = None  # component id, e.g. "customtc"
    # PrimeFaces Ajax wiring lifted from the buttons' own onclick handlers
    # (execute/render search expressions differ per track).
    run_execute: str | None = None
    run_render: str | None = None
    save_execute: str | None = None
    form_fields: dict[str, str] = field(default_factory=dict)
    # Snapshot poll (free editors): Run/Save evaluate the server-side
    # snapshot, so it must be posted before them (verified live).
    snapshot_poll: str | None = None
    snapshot_execute: str | None = None
    snapshot_render: str | None = None
    # View Solution content rendered in the editor page (#solndiv),
    # keyed by language label (C/Java/Python3/CPP23) when permitted.
    solutions: dict[str, str] = field(default_factory=dict)


@dataclass
class RunResult:
    text: str
    success: bool | None  # None = terminal but unclassified
    custom: bool = False
    polls: int = 0
