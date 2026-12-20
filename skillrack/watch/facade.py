"""Headed-browser watch facade: sync Playwright isolated in a worker thread.

Sync Playwright's event loop breaks InquirerPy prompts in the main thread
("asyncio.run() cannot be called from a running event loop"), so browser
calls run on a dedicated worker via a command queue.
"""

from __future__ import annotations

import contextlib
import logging
import queue
import threading
from pathlib import Path
from typing import Self

import httpx

from .calls import WorkerCalls
from .ops import WatchError

logger = logging.getLogger(__name__)

START_TIMEOUT_S = 180
CALL_TIMEOUT_S = 300
STOP_TIMEOUT_S = 30


class BrowserWatch(WorkerCalls):
    def __init__(
        self, client: httpx.Client, *, shot_dir: str | Path = "watch-shots",
        headed: bool = True, pause_s: float = 2.5,
    ) -> None:
        self._client = client
        self.shot_dir = Path(shot_dir)
        self.headed = headed
        self.pause_s = pause_s
        self._queue: queue.Queue = queue.Queue()
        self._thread: threading.Thread | None = None
        self._stop_requested = False

    # -- lifecycle --

    def start(self) -> Self:
        if self._thread is not None and self._thread.is_alive():
            raise WatchError("watch browser already started")
        ready: queue.Queue = queue.Queue()
        self._stop_requested = False
        self._thread = threading.Thread(
            target=self._worker_main, args=(ready,), daemon=True
        )
        self._thread.start()
        try:
            outcome = ready.get(timeout=START_TIMEOUT_S)
        except queue.Empty as exc:
            self.stop()
            raise WatchError(
                f"watch browser did not start within {START_TIMEOUT_S}s"
            ) from exc
        if isinstance(outcome, Exception):
            # The worker already exited; clear the stale reference so a
            # later _call() fails fast instead of queueing forever.
            self.stop()
            raise outcome
        return self

    def _worker_main(self, ready: queue.Queue) -> None:
        # Local import: worker -> mirror -> facade would otherwise be a cycle.
        from .worker import _SyncWatchSession

        session = _SyncWatchSession(
            self._client, shot_dir=self.shot_dir,
            headed=self.headed, pause_s=self.pause_s,
        )
        try:
            session.start()
        except Exception as exc:  # noqa: BLE001 - surfaced to the caller
            with contextlib.suppress(Exception):
                session.stop()
            ready.put(exc)
            return
        ready.put(None)
        try:
            while True:
                item = self._queue.get()
                if item is None:
                    break
                if item.cancelled:
                    continue
                try:
                    result = getattr(session, item.name)(*item.args, **item.kwargs)
                    item.future.set_result(result)
                except Exception as exc:  # noqa: BLE001 - surfaced to the caller
                    item.future.set_exception(exc)
        finally:
            session.stop()

    def stop(self) -> None:
        thread = self._thread
        if thread is None:
            return
        if not self._stop_requested:
            self._queue.put(None)
            self._stop_requested = True
        thread.join(timeout=STOP_TIMEOUT_S)
        if thread.is_alive():
            logger.warning("watch worker did not stop within %ss", STOP_TIMEOUT_S)
            return
        self._thread = None

    def __enter__(self) -> Self:
        return self.start()

    def __exit__(self, *exc) -> None:
        self.stop()
