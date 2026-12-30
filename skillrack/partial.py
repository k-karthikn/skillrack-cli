"""PrimeFaces partial-response parsing (``<partial-response>`` XML).

Shared by ``problems.paging`` and ``solver``; kept at package top level
so neither feature package imports the other.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from html import unescape

from .htmltext import html_to_text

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
        if "<redirect" in xml_text:
            raise PartialResponseError(
                "the site expired the view (redirect) -- retry the command"
            ) from exc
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


def pf_list(value: str) -> str:
    """PrimeFaces joins execute/render ids with SPACES, not commas.

    A comma-joined value is treated as one bogus component id and the
    action silently no-ops (verified live 2026-12-13).
    """
    return " ".join(value.replace(",", " ").split())


@dataclass(frozen=True)
class PfAction:
    """A PrimeFaces Ajax action lifted from a button's ``onclick``."""

    source: str
    form: str = ""
    process: str = ""
    render: str = ""
    event: str = ""

    def ajax_fields(self) -> dict[str, str]:
        """The ``jakarta.faces.partial.*`` fields for posting this action."""
        fields = {
            "jakarta.faces.partial.ajax": "true",
            "jakarta.faces.source": self.source,
        }
        if self.process:
            fields["jakarta.faces.partial.execute"] = pf_list(self.process)
        if self.render:
            fields["jakarta.faces.partial.render"] = pf_list(self.render)
        if self.event:
            # ``partial.event`` is the DOM event (click/change/...), which
            # the ab() config does not carry -- callers that know it (e.g.
            # a valueChange toggle) add it themselves.
            fields["jakarta.faces.behavior.event"] = self.event
        return fields


def parse_pf_ab(text: str) -> PfAction | None:
    """Parse the first ``PrimeFaces.ab({s:..,f:..,p:..,u:..})`` in text.

    Handles plain ``ab(...)`` and ``bcn(...)`` wrappers, ``&quot;``-escaped
    markup, and keys in any order/subset. ``None`` when no action is present.
    """
    match = re.search(r"PrimeFaces\.ab\(\{([^}]*)\}?", unescape(text))
    if match is None:
        return None
    body = match.group(1)

    def pick(key: str) -> str:
        found = re.search(rf'\b{key}:"([^"]*)"', body)
        return found.group(1) if found else ""

    source = pick("s")
    if not source:
        return None
    return PfAction(
        source=source,
        form=pick("f"),
        process=pick("p"),
        render=pick("u"),
        event=pick("e"),
    )


def find_poll_id(*texts: str) -> str | None:
    """Locate a PrimeFaces Poll widget id in page/response markup."""
    for text in texts:
        match = re.search(r'cw\("Poll",[^)]*?\{id:"([^"]+)"', text)
        if match:
            return match.group(1)
        action = parse_pf_ab(text)
        if action is not None and action.form == "code":
            return action.source
        match = re.search(rf'id="({DEFAULT_POLL_ID})"', text)
        if match:
            return match.group(1)
    return None
