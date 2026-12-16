"""PrimeFaces partial-response parsing (``<partial-response>`` XML).

Shared by ``problems.paging`` and ``solver``; kept at package top level
so neither feature package imports the other.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from .htmltext import html_to_text, text_of
from .htmlutil import first, parse_html

VIEWSTATE_UPDATE_RE = re.compile(r"jakarta\.faces\.ViewState")
DEFAULT_POLL_ID = "j_id_9c"

# Substrings that mean the async Run finished (docs/02-problems.md).
TERMINAL_MARKERS = ("has passed", "did not pass", "SUCCESS")


class PartialResponseError(RuntimeError):
    """A PrimeFaces partial-response document could not be parsed."""


def partial_updates(xml_text: str) -> dict[str, str]:
    """Map update id -> inner HTML/text for a partial-response document."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        snippet = xml_text[:200].replace("\n", " ")
        raise PartialResponseError(
            f"malformed partial response ({exc}); payload starts: {snippet!r}"
        ) from exc
    updates: dict[str, str] = {}
    for node in root.iter("update"):
        updates[node.get("id") or ""] = "".join(node.itertext())
    return updates


def viewstate_of_partial(xml_text: str, fallback: str) -> str:
    """Latest ViewState from a partial response (or the fallback value)."""
    for update_id, content in partial_updates(xml_text).items():
        if VIEWSTATE_UPDATE_RE.search(update_id):
            value = content.strip()
            if value:
                return value
    return fallback


def progress_text(updates: dict[str, str]) -> str:
    return html_to_text(updates.get("progresspanel", ""))


def progresspanel_text(page_html: str) -> str:
    """Text of the #progresspanel div in a full (non-Ajax) page."""
    root = parse_html(page_html)
    node = first(root, lambda n: n.attrs.get("id") == "progresspanel")
    return text_of(node) if node is not None else ""


def _growl_summaries(srmsg_html: str) -> list[str]:
    """Growl message summaries live in widget-config JSON inside <script>,
    which html_to_text strips -- extract them raw (verified live)."""
    found: list[str] = []
    for match in re.finditer(r"""summary:\s*["']([^"']*)["']""", srmsg_html):
        if match.group(1):
            found.append(match.group(1))
    return found


def result_text(updates: dict[str, str]) -> str:
    parts = [progress_text(updates), html_to_text(updates.get("srmsg", ""))]
    parts.extend(_growl_summaries(updates.get("srmsg", "")))
    return "\n".join(p for p in parts if p).strip()


def is_terminal(text: str) -> bool:
    return any(marker in text for marker in TERMINAL_MARKERS)


def is_success(text: str) -> bool | None:
    if "has passed" in text:
        return True
    if "did not pass" in text:
        return False
    return None


def find_poll_id(*texts: str) -> str | None:
    """Locate a PrimeFaces Poll widget id in page/response markup."""
    for text in texts:
        match = re.search(r'cw\("Poll",[^)]*?\{id:"([^"]+)"', text)
        if match:
            return match.group(1)
        match = re.search(r'PrimeFaces\.ab\(\{s:"([^"]+)",f:"code",p:"\1"', text)
        if match:
            return match.group(1)
        match = re.search(rf'id="({DEFAULT_POLL_ID})"', text)
        if match:
            return match.group(1)
    return None
