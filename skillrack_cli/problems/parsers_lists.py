"""Parsers for levels / categories / tracks / sets / problem lists."""

from __future__ import annotations

import re
from html import unescape
from urllib.parse import parse_qs, urlparse

from ..htmlutil import (
    card_of,
    classes_of,
    description_of,
    first,
    header_text,
    iter_nodes,
    parse_html,
    text_of,
)
from .models import (
    CATEGORY_BUTTON_RE,
    PROBLEM_BUTTON_RE,
    PROBLEM_TITLE_RE,
    SET_BUTTON_RE,
    TRACK_BUTTON_RE,
    Category,
    Level,
    Problem,
    ProgramSet,
    Track,
)


def parse_levels(html: str) -> list[Level]:
    root = parse_html(html)
    levels: list[Level] = []
    for node in iter_nodes(root):
        if node.tag != "a":
            continue
        href = unescape(node.attrs.get("href", ""))
        parsed = urlparse(href)
        lev_param = parse_qs(parsed.query).get("lev", [None])[0]
        is_lev1 = parsed.path.endswith("/lev1.xhtml")
        if not is_lev1 and lev_param is None:
            continue
        card = card_of(node)
        header = (
            first(card, lambda n: n.tag == "div" and "header" in classes_of(n))
            if card is not None
            else None
        )
        label = text_of(header) if header is not None else ""
        # Prime (lev=100) deliberately excluded -- not supported.
        if not label or not label.startswith("Level"):
            continue
        lev = 1 if is_lev1 else int(lev_param)  # type: ignore[arg-type]
        levels.append(Level(label=label, lev=lev, href=href))
    return levels


def parse_categories(html: str) -> list[Category]:
    root = parse_html(html)
    categories: list[Category] = []
    for node in iter_nodes(root):
        match = CATEGORY_BUTTON_RE.match(node.attrs.get("id", ""))
        if not match:
            continue
        card = card_of(node) or node
        title, label = header_text(card)
        categories.append(
            Category(
                index=int(match.group(1)),
                title=title,
                description=description_of(card),
                label=label,
                button_id=node.attrs["id"],
            )
        )
    return sorted(categories, key=lambda c: c.index)


def parse_tracks(html: str) -> list[Track]:
    root = parse_html(html)
    tracks: list[Track] = []
    for node in iter_nodes(root):
        match = TRACK_BUTTON_RE.match(node.attrs.get("id", ""))
        if not match:
            continue
        card = card_of(node) or node
        title, _label = header_text(card)
        tracks.append(
            Track(
                index=int(match.group(1)),
                title=title,
                description=description_of(card),
                button_id=node.attrs["id"],
            )
        )
    return sorted(tracks, key=lambda t: t.index)


def parse_sets(html: str) -> list[ProgramSet]:
    root = parse_html(html)
    sets: list[ProgramSet] = []
    for node in iter_nodes(root):
        match = SET_BUTTON_RE.match(node.attrs.get("id", ""))
        if not match:
            continue
        card = card_of(node) or node
        bold = first(card, lambda n: n.tag == "b")
        text = text_of(card)
        language_match = re.search(r"Language:\s*([A-Za-z0-9+#]+)", text)
        count_match = re.search(r"Challenges Count:\s*(\d+)", text)
        sets.append(
            ProgramSet(
                index=int(match.group(1)),
                title=text_of(bold) if bold is not None else "",
                language=language_match.group(1) if language_match else None,
                challenges_count=int(count_match.group(1)) if count_match else None,
                button_id=node.attrs["id"],
            )
        )
    return sorted(sets, key=lambda s: s.index)


def parse_problems(html: str) -> list[Problem]:
    root = parse_html(html)
    problems: list[Problem] = []
    for node in iter_nodes(root):
        match = PROBLEM_BUTTON_RE.match(node.attrs.get("id", ""))
        if not match:
            continue
        card = card_of(node) or node
        bold = first(card, lambda n: n.tag == "b")
        raw_title = text_of(bold) if bold is not None else ""
        title_match = PROBLEM_TITLE_RE.match(raw_title)
        solved_match = re.search(r"Solved By\s*([\d,]+)\s*Users", text_of(card))
        problems.append(
            Problem(
                index=int(match.group(1)),
                title=title_match.group(1).strip() if title_match else raw_title,
                program_id=int(title_match.group(2)) if title_match else None,
                solved_by=(
                    int(solved_match.group(1).replace(",", ""))
                    if solved_match
                    else None
                ),
                button_id=node.attrs["id"],
            )
        )
    return sorted(problems, key=lambda p: p.index)
