"""Parse /faces/ui/reputation.xhtml (Team Medals)."""

from __future__ import annotations

import re

from ..htmltext import cells_of, raw_text, text_of
from ..htmlutil import Node, classes_of, first, iter_nodes, parse_html
from .models import BranchMedal, MedalCounts, MedalsResult, StudentMedal, TeamMedal

REPUTE_PATH = "/faces/ui/reputation.xhtml"
FORM_MARKER = "repute_SUBMIT"
TABLE_ID = "rptbl"

_ROWCOUNT_RE = re.compile(r"rowCount:(\d+)")


def _int(text: str | None) -> int:
    digits = "".join(ch for ch in text or "" if ch.isdigit())
    return int(digits) if digits else 0


def _stat_counts(card: Node) -> MedalCounts:
    counts = MedalCounts()
    for stat in iter_nodes(card):
        if stat.tag != "div" or "statistic" not in classes_of(stat):
            continue
        label = first(stat, lambda n: n.tag == "div" and "label" in classes_of(n))
        value = first(stat, lambda n: n.tag == "div" and "value" in classes_of(n))
        name = text_of(label).lower() if label is not None else ""
        num = _int(text_of(value)) if value is not None else 0
        if "gold" in name:
            counts.gold = num
        elif "silver" in name:
            counts.silver = num
        elif "bronze" in name:
            counts.bronze = num
    return counts


def _section_cards(root: Node) -> dict[str, list[Node]]:
    out: dict[str, list[Node]] = {"own": [], "branch": [], "team": []}
    cur = "own"
    for node in iter_nodes(root):
        if node.tag == "div" and "ribbon" in classes_of(node):
            label = text_of(node).lower()
            if "branch" in label:
                cur = "branch"
            elif "team" in label:
                cur = "team"
        elif node.tag == "div" and "card" in classes_of(node):
            out[cur].append(node)
    return out


def _card_label(card: Node, *wanted: str) -> str | None:
    wanted_set = set(wanted)
    for node in iter_nodes(card):
        if (node.tag == "span" and "label" in classes_of(node)
                and wanted_set.issubset(set(classes_of(node)))):
            return text_of(node) or None
    return None


def _parse_card(card: Node, kind: str):
    name = _card_label(card, "black")
    if not name:
        return None
    counts = _stat_counts(card)
    if kind == "team":
        staff_text = _card_label(card, "grey", "circular") or ""
        return TeamMedal(
            team=name,
            staff=[s.strip() for s in staff_text.split("/") if s.strip()],
            counts=counts,
        )
    return BranchMedal(branch=name, counts=counts)


def parse_summary(html: str) -> MedalsResult:
    """Parse own/branch/team medal cards from the full reputation page."""
    root = parse_html(html)
    sections = _section_cards(root)
    own = _stat_counts(sections["own"][0]) if sections["own"] else MedalCounts()
    branches = [b for b in (_parse_card(c, "branch") for c in sections["branch"]) if b]
    teams = [t for t in (_parse_card(c, "team") for c in sections["team"]) if t]
    return MedalsResult(own=own, branches=branches, teams=teams)


def _student_rows(root: Node) -> list[Node]:
    tbody = first(root, lambda n: n.attrs.get("id") == f"{TABLE_ID}_data")
    scope = tbody if tbody is not None else root
    return [n for n in iter_nodes(scope) if n.tag == "tr" and "data-ri" in n.attrs]


def _medal_counts(vals: list) -> MedalCounts:
    return MedalCounts(
        gold=_int(vals[2]) if len(vals) > 2 else 0,
        silver=_int(vals[3]) if len(vals) > 3 else 0,
        bronze=_int(vals[4]) if len(vals) > 4 else 0,
    )


def _parse_student_row(row: Node) -> StudentMedal | None:
    cells = [c for c in row.children if not isinstance(c, str) and c.tag == "td"]
    if len(cells) < 2:
        return None
    lines = [ln.strip() for ln in raw_text(cells[0]).splitlines() if ln.strip()]
    if len(lines) >= 3:
        name, branch, reg = lines[0], lines[1], lines[2]
    else:
        tokens = text_of(cells[0]).split()
        if len(tokens) < 3:
            return None
        name, branch, reg = " ".join(tokens[:-2]), tokens[-2], tokens[-1]
    nested = first(cells[1], lambda n: n.tag == "tr")
    vals = cells_of(nested) if nested is not None else cells_of(row)[1:]
    return StudentMedal(
        rank=_int(row.attrs.get("data-ri")) + 1,
        name=name, branch=branch, registration=reg,
        level=vals[0] if len(vals) > 0 else "",
        school=_int(vals[1]) if len(vals) > 1 else 0,
        counts=_medal_counts(vals),
    )


def parse_student_rows(fragment: str) -> list[StudentMedal]:
    """Parse student rows from a full page or Ajax row fragment."""
    root = parse_html(fragment)
    return [e for e in map(_parse_student_row, _student_rows(root)) if e]


def find_filter_field(html: str) -> str:
    """Discover the rptbl column filter input id (JSF generated id)."""
    match = re.search(r'id="(rptbl:[^"]*:filter)"', html)
    return match.group(1) if match else "rptbl:j_id_44:filter"


def row_count_of(html: str) -> int:
    """Total row count from paginator config, else 0."""
    match = _ROWCOUNT_RE.search(html)
    return int(match.group(1)) if match else 0


def rows_per_page_of(html: str) -> int:
    """Rows per page from the paginator config, else 50."""
    match = re.search(r"rows:(\d+)", html)
    return int(match.group(1)) if match else 50
