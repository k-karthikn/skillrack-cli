"""Shared test support: temp config dir + mock-transport client factory."""

from __future__ import annotations

import os
import tempfile

import httpx

from skillrack_cli import session

_TMP: tempfile.TemporaryDirectory | None = None


def ensure_temp_config() -> None:
    """Point SKILLRACK_CONFIG_DIR at a throwaway dir (never the real one)."""
    global _TMP
    if os.environ.get("SKILLRACK_CONFIG_DIR"):
        return
    if _TMP is None:
        _TMP = tempfile.TemporaryDirectory()
    os.environ["SKILLRACK_CONFIG_DIR"] = _TMP.name


ensure_temp_config()


def make_client(handler, base_url: str | None = None) -> httpx.Client:
    return httpx.Client(
        base_url=base_url or session.BASE_URL,
        transport=httpx.MockTransport(handler),
        follow_redirects=True,
        headers={"User-Agent": session.USER_AGENT},
    )
