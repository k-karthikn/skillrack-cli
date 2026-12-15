"""Headed-browser watch facade: sync Playwright isolated in a worker thread.

Playwright's sync API runs an event loop in its caller's thread, which
breaks prompt_toolkit/InquirerPy prompts in the main thread
("asyncio.run() cannot be called from a running event loop"). So all
browser work happens on a dedicated worker thread via a command queue;
the main thread only submits calls and waits for results.
"""

from __future__ import annotations

import queue
import threading
from concurrent.futures import Future
from pathlib import Path

import httpx


from .ops import WatchError  # noqa: E402,F401


class BrowserWatch:
    def __init__(
        self,
        client: httpx.Client,
        *,
        shot_dir: str | Path = "watch-shots",
        headed: bool = True,
        pause_s: float = 2.5,
    ) -> None:
        self._client = client
        self.shot_dir = Path(shot_dir)
        self.headed = headed
        self.pause_s = pause_s
        self._queue: queue.Queue = queue.Queue()
        self._thread: threading.Thread | None = None
        self._session = None

    # -- lifecycle --

    def start(self) -> "BrowserWatch":
        ready: queue.Queue = queue.Queue()
        self._thread = threading.Thread(
            target=self._worker_main, args=(ready,), daemon=True
        )
        self._thread.start()
        outcome = ready.get(timeout=180)
        if isinstance(outcome, Exception):
            raise outcome
        return self

    def _worker_main(self, ready: queue.Queue) -> None:
        from .worker import _SyncWatchSession  # noqa: PLC0415

        session = _SyncWatchSession(
            self._client, shot_dir=self.shot_dir,
            headed=self.headed, pause_s=self.pause_s,
        )
        self._session = session
        try:
            session.start()
        except Exception as exc:  # noqa: BLE001 - surfaced to caller
            ready.put(exc)
            return
        ready.put(None)
        while True:
            item = self._queue.get()
            if item is None:
                break
            name, args, kwargs, future = item
            try:
                result = getattr(session, name)(*args, **kwargs)
                future.set_result(result)
            except Exception as exc:  # noqa: BLE001 - surfaced to caller
                future.set_exception(exc)
        session.stop()

    def stop(self) -> None:
        if self._thread is not None:
            self._queue.put(None)
            self._thread.join(timeout=30)
            self._thread = None

    def __enter__(self) -> "BrowserWatch":
        return self.start()

    def __exit__(self, *exc) -> None:
        self.stop()

    # -- proxied session calls (executed on the worker thread) --

    def _call(self, name: str, *args, **kwargs):
        if self._thread is None:
            raise WatchError("watch browser not started")
        future: Future = Future()
        self._queue.put((name, args, kwargs, future))
        return future.result(timeout=300)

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
        from .mirror import mirror_to_gate as _m  # noqa: PLC0415

        _m(self, **kwargs)

    def mirror_to_editor(self, **kwargs) -> None:
        from .mirror import mirror_to_editor as _m  # noqa: PLC0415

        _m(self, **kwargs)


from .mirror import watch_session  # noqa: E402,F401
