"""Short-lived best-effort cache for complete catalogue crawls.

Adapted from eiga-cli's CatalogueCache: sha256-keyed JSON files,
TTL + size caps, atomic replace via temp file in the same directory.
Only *complete* crawls are cached (callers decide); a partial result
must never masquerade as a full catalogue.
"""

from __future__ import annotations

import hashlib
import json
import tempfile
import time
from pathlib import Path
from typing import Any

TTL_SECONDS = 15 * 60
MAX_BYTES = 4_000_000


class CatalogueCache:
    def __init__(self, directory: Path, ttl_seconds: int = TTL_SECONDS):
        self.directory = Path(directory)
        self.ttl_seconds = ttl_seconds

    def _path(self, key: str) -> Path:
        digest = hashlib.sha256(key.encode()).hexdigest()
        return self.directory / f"{digest}.json"

    def load(self, key: str) -> Any | None:
        try:
            path = self._path(key)
            if path.stat().st_size > MAX_BYTES:
                return None
            payload = json.loads(path.read_text(encoding="utf-8"))
            age = time.time() - float(payload["saved_at"])
            if payload["url"] != key or not 0 <= age < self.ttl_seconds:
                return None
            return payload["data"]
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def save(self, key: str, data: Any) -> None:
        temporary: Path | None = None
        try:
            self.directory.mkdir(parents=True, exist_ok=True)
            payload = json.dumps(
                {"url": key, "saved_at": time.time(), "data": data}
            )
            if len(payload.encode("utf-8")) > MAX_BYTES:
                return
            with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", dir=self.directory, delete=False
            ) as stream:
                stream.write(payload)
                temporary = Path(stream.name)
            temporary.replace(self._path(key))
        except OSError:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
