"""Shared test support: temp config dir + mock-transport client factory."""

from __future__ import annotations

import os
import tempfile

import httpx

from skillrack import session

VS_UPDATE = "j_id__v_0:jakarta.faces.ViewState:1"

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


def partial_xml(updates: dict[str, str]) -> str:
    body = "".join(
        f'<update id="{uid}"><![CDATA[{content}]]></update>'
        for uid, content in updates.items()
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f"<partial-response><changes>{body}</changes></partial-response>"
    )


def partial_fragment(
    update_id: str, fragment: str, view_state: str = "VS2"
) -> str:
    return partial_xml({update_id: fragment, VS_UPDATE: view_state})


class FakePrompter:
    def __init__(self, answers: list) -> None:
        self.answers = list(answers)

    def select(self, message: str, choices: list[str]) -> str:
        answer = self.answers.pop(0)
        assert answer in choices, f"{answer!r} not in {choices}"
        return answer

    def fuzzy(self, message: str, choices: list[str]) -> str:
        return self.select(message, choices)

    def confirm(self, message: str) -> bool:
        return bool(self.answers.pop(0))

    def text(self, message: str) -> str:
        return str(self.answers.pop(0))
