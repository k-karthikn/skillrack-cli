"""Queued calls into the watch worker thread (proxied session methods)."""

from __future__ import annotations

import queue
from concurrent.futures import Future
from concurrent.futures import TimeoutError as FutureTimeout
from dataclasses import dataclass

from .ops import WatchError

CALL_TIMEOUT_S = 300


@dataclass
class _Command:
    name: str
    args: tuple
    kwargs: dict
    future: Future
    cancelled: bool = False


class WorkerCalls:
    """Mixin: submit a session method to the worker and await its result."""

    _queue: queue.Queue
    _thread: object | None

    def _call(self, name: str, *args, **kwargs):
        if self._thread is None:
            raise WatchError("watch browser not started")
        future: Future = Future()
        command = _Command(name, args, kwargs, future)
        self._queue.put(command)
        try:
            return future.result(timeout=CALL_TIMEOUT_S)
        except FutureTimeout as exc:
            command.cancelled = True
            raise WatchError(
                f"watch call {name!r} timed out after {CALL_TIMEOUT_S}s"
            ) from exc

    def screenshot(self, label: str) -> None:
        self._call("screenshot", label)

    def goto(self, url: str, label: str = "page") -> None:
        self._call("goto", url, label)

    def click_id(self, element_id: str, label: str = "click") -> None:
        self._call("click_id", element_id, label)

    def click_nth(self, prefix: str, suffix: str, index: int, label: str) -> None:
        self._call("click_nth", prefix, suffix, index, label)

    def click_level(self, level: int, label: str = "level") -> None:
        self._call("click_level", level, label)

    def fill_captcha(self) -> None:
        self._call("fill_captcha")

    def show_code(self, code: str) -> None:
        self._call("show_code", code)

    def show_blanks(self, values) -> None:
        self._call("show_blanks", list(values))

    def mirror_to_gate(self, **kwargs) -> None:
        self._call("mirror_to_gate", **kwargs)

    def mirror_to_editor(self, **kwargs) -> None:
        self._call("mirror_to_editor", **kwargs)
