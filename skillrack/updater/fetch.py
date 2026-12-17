"""HTTP fetching for the updater (httpx, redirect-following)."""

from __future__ import annotations

from pathlib import Path

import httpx


def http_get(url: str) -> bytes:
    with httpx.Client(follow_redirects=True, timeout=60.0) as client:
        response = client.get(url)
        response.raise_for_status()
        return response.content


def http_download(url: str, dest: Path) -> None:
    with (
        httpx.Client(follow_redirects=True, timeout=300.0) as client,
        client.stream("GET", url) as response,
    ):
        response.raise_for_status()
        with dest.open("wb") as fh:
            for chunk in response.iter_bytes():
                fh.write(chunk)
