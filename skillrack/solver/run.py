"""Run + result poll (browser-exact payloads, captured 2026-12-13)."""

from __future__ import annotations

import time
from collections.abc import Callable

import httpx

from ..partial import (
    DEFAULT_POLL_ID,
    find_poll_id,
    is_success,
    is_terminal,
    partial_updates,
)
from ..problems.list_cache import clear_problem_list_cache
from .models import Editor, RunResult, SolverError
from .payload import pf_list, post_snapshot
from .run_payload import post_run, run_overrides


def _poll_run(
    client: httpx.Client,
    editor: Editor,
    overrides: dict[str, str],
    poll_id: str,
    initial_text: str,
    *,
    timeout_s: float,
    poll_interval_s: float,
    sleep: Callable[[float], None],
    custom: bool,
) -> RunResult:
    polls = 0
    last_text = initial_text
    last_updates: dict[str, str] = {}
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        sleep(poll_interval_s)
        poll_overrides = dict(overrides)
        poll_overrides[poll_id] = poll_id
        xml, last_text = post_run(
            client,
            editor,
            poll_overrides,
            source=poll_id,
            execute=poll_id,
            render="progresspanel hintsoln",
            what="run poll",
        )
        last_updates = partial_updates(xml)
        polls += 1
        if is_terminal(last_text):
            return RunResult(
                last_text, is_success(last_text), custom=custom, polls=polls,
                updates=last_updates,
            )
    return RunResult(
        last_text, None, custom=custom, polls=polls, updates=last_updates
    )


def _validate_run(
    editor: Editor, code: str | None, blanks: list[str] | None
) -> None:
    if not editor.run_button:
        raise SolverError("editor has no Run button")
    if editor.kind == "free" and code is None:
        raise SolverError("free editor run needs code=")
    if editor.kind == "multifib" and (
        blanks is None or len(blanks) != len(editor.blank_fields)
    ):
        raise SolverError(
            f"multifib run needs {len(editor.blank_fields)} blanks "
            f"(got {0 if blanks is None else len(blanks)})"
        )


def _start_run(
    client: httpx.Client,
    editor: Editor,
    overrides: dict[str, str],
    *,
    code: str | None,
    language: str | None,
) -> tuple[str, str]:
    if editor.kind == "free":
        post_snapshot(client, editor, code or "", language)
    return post_run(
        client,
        editor,
        overrides,
        source=editor.run_button,
        execute=pf_list(
            editor.run_execute or f"codeeditorpanel,{editor.run_button}"
        ),
        render=pf_list(editor.run_render or "progresspanel,srmsg"),
        what="run",
    )


def run_solution(
    client: httpx.Client,
    editor: Editor,
    *,
    code: str | None = None,
    blanks: list[str] | None = None,
    language: str | None = None,
    custom: tuple[str, str] | None = None,
    timeout_s: float = 180.0,
    poll_interval_s: float = 5.0,
    sleep: Callable[[float], None] = time.sleep,
) -> RunResult:
    """Run code/blanks (custom test if given, else real evaluation).

    WARNING: a successful *real* run marks the problem solved.
    """
    _validate_run(editor, code, blanks)
    overrides = run_overrides(
        client,
        editor,
        code=code,
        blanks=blanks,
        language=language,
        custom=custom,
    )
    xml_text, text = _start_run(
        client, editor, overrides, code=code, language=language
    )
    updates = partial_updates(xml_text)
    if is_terminal(text):
        return _run_result(
            RunResult(
                text, is_success(text), custom=custom is not None,
                updates=updates,
            ),
            custom,
        )
    poll_id = find_poll_id(xml_text) or DEFAULT_POLL_ID
    return _run_result(
        _poll_run(
            client,
            editor,
            overrides,
            poll_id,
            text,
            timeout_s=timeout_s,
            poll_interval_s=poll_interval_s,
            sleep=sleep,
            custom=custom is not None,
        ),
        custom,
    )


def _run_result(result: RunResult, custom: tuple[str, str] | None) -> RunResult:
    if custom is None and result.success:
        clear_problem_list_cache()  # solved problem leaves every cached list
    return result
