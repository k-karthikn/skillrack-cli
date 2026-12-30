"""Already-scheduled tests on testhome: list + Take (shared by code/MCQ).

Buttons are discovered by their visible label; titles/refs/windows are
parsed from the enclosing card/row. Nothing here hard-codes generated
component ids -- the row index comes from the button id when present.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import httpx

from . import nav
from .htmltext import text_of
from .htmlutil import card_of, control_text, iter_nodes, node_id, parse_html

TEST_HOME_PATH = "/faces/candidate/testhome.xhtml?TT=ALL"
TEST_HOME_POST_PATH = "/faces/candidate/testhome.xhtml"
TAKE_LABEL = "Take Test"

WINDOW_RE = re.compile(
    r"\d{1,2}-[A-Za-z]{3}-\d{4}\s+\d{1,2}:\d{2}\s*(?:to|->|→)\s*"
    r"\d{1,2}-[A-Za-z]{3}-\d{4}\s+\d{1,2}:\d{2}"
)
REF_ID_RE = re.compile(r"\((\d+)\)")
BUTTON_ROW_RE = re.compile(r"^[^:]+:(\d+):")


@dataclass
class ScheduledTest:
    index: int
    title: str
    ref_id: int | None
    window: str | None
    take_button: str


def _row_text(node) -> str:
    card = card_of(node.parent) if node.parent is not None else None
    if card is not None:
        return text_of(card)
    current = node.parent
    while current is not None:
        if current.tag == "tr":
            return text_of(current)
        current = current.parent
    return ""


def _is_take_button(node) -> bool:
    if node.tag == "button":
        text = control_text(node)
    elif node.tag == "input":
        text = node.attrs.get("value", "")
    else:
        return False
    return text.strip().lower() == TAKE_LABEL.lower()


def parse_scheduled_tests(html: str) -> list[ScheduledTest]:
    tests: list[ScheduledTest] = []
    for node in iter_nodes(parse_html(html)):
        if not _is_take_button(node):
            continue
        take_button = node_id(node) or ""
        if not take_button:
            continue
        row = _row_text(node)
        ref_match = REF_ID_RE.search(row)
        ref_id = int(ref_match.group(1)) if ref_match else None
        title = row[: ref_match.start()].strip() if ref_match else row
        window = WINDOW_RE.search(row)
        match = BUTTON_ROW_RE.match(take_button)
        index = int(match.group(1)) if match else len(tests)
        tests.append(
            ScheduledTest(
                index=index,
                title=title,
                ref_id=ref_id,
                window=window.group(0) if window else None,
                take_button=take_button,
            )
        )
    return sorted(tests, key=lambda t: t.index)


def list_scheduled(client: httpx.Client, error: type[Exception]) -> list[ScheduledTest]:
    """Read-only list of currently scheduled tests on testhome."""
    return parse_scheduled_tests(
        nav.get_html(client, TEST_HOME_PATH, "tests home", error)
    )


def pick_scheduled(
    tests: list[ScheduledTest],
    *,
    index: int | None = None,
    ref_id: int | None = None,
    error: type[Exception],
) -> ScheduledTest:
    if not tests:
        raise error("no scheduled tests on this account")
    if ref_id is not None:
        chosen = next((t for t in tests if t.ref_id == ref_id), None)
        if chosen is None:
            raise error(
                f"scheduled test {ref_id} not found "
                f"(available: {[t.ref_id for t in tests]})"
            )
        return chosen
    wanted = 0 if index is None else index
    chosen = next((t for t in tests if t.index == wanted), None)
    if chosen is None:
        raise error(
            f"scheduled test index {wanted} not found "
            f"(available: {[t.index for t in tests]})"
        )
    return chosen


def take_scheduled(
    client: httpx.Client,
    html: str,
    chosen: ScheduledTest,
    *,
    error: type[Exception],
) -> str:
    """Post the chosen test's Take button; returns the instructions page."""
    return nav.post_button(
        client,
        html,
        chosen.take_button,
        TEST_HOME_POST_PATH,
        f"take test {chosen.title}",
        error,
    )
