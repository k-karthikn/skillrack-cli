"""View Solved (viewsolved.xhtml): per-set solved counts, read-only.

The selector form posts ``solcnt:j_id_3k_input`` (tr/co/te) plus the
Show button. ⚠️ The response page's tracks table also contains
“Check Pending Programs” submit inputs (``solcnt:tbl:<row>:j_id_43``)
— clicking one ENABLES pending programs (state-changing). This module
never sends those ids; its POST body is exactly selector+Show+marker.
Mapped in docs/06-programs-courses.md.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import httpx

from ..htmlutil import first, iter_nodes, parse_html, text_of
from ..session import find_form_with_field
from .nav import check_response

VIEW_SOLVED_PATH = "/faces/candidate/viewsolved.xhtml"
SELECTOR_FIELD = "solcnt:j_id_3k_input"
SHOW_BUTTON = "solcnt:j_id_3o"
SOLVED_TYPES = {"tracks": "tr", "tutorials": "co", "tests": "te"}

TOTAL_RE = re.compile(r"(\d+)\s+Programs Solved")


@dataclass
class SolvedRow:
    title: str
    count: int


@dataclass
class SolvedList:
    kind: str
    total: int | None
    rows: list[SolvedRow]


def parse_solved(html: str) -> tuple[int | None, list[SolvedRow]]:
    root = parse_html(html)
    total_match = TOTAL_RE.search(text_of(root))
    total = int(total_match.group(1)) if total_match else None
    tbody = first(root, lambda n: n.attrs.get("id") == "solcnt:tbl_data")
    rows: list[SolvedRow] = []
    if tbody is None:
        return total, rows
    for node in iter_nodes(tbody):
        if node.tag != "tr":
            continue
        cells = [
            text_of(cell)
            for cell in node.children
            if not isinstance(cell, str) and cell.tag == "td"
        ]
        if len(cells) < 2 or not cells[0]:
            continue
        try:
            count = int(cells[1].replace(",", ""))
        except ValueError:
            continue
        rows.append(SolvedRow(title=cells[0], count=count))
    return total, rows


def fetch_solved(client: httpx.Client, kind: str) -> SolvedList:
    """Solved counts for tracks|tutorials|tests (read-only Show post)."""
    code = SOLVED_TYPES.get(kind)
    if code is None:
        raise ValueError(
            f"unknown solved type {kind!r} (expected one of {sorted(SOLVED_TYPES)})"
        )
    page = check_response(client.get(VIEW_SOLVED_PATH), "view-solved page")
    form = find_form_with_field(page, SELECTOR_FIELD)
    if form is None:
        raise RuntimeError("view-solved selector form not found")
    data = {
        SELECTOR_FIELD: code,
        SHOW_BUTTON: "",
        "solcnt_SUBMIT": "1",
        "jakarta.faces.ViewState": dict(form.fields)["jakarta.faces.ViewState"],
    }
    html = check_response(
        client.post(VIEW_SOLVED_PATH, data=data), f"view-solved {kind}"
    )
    total, rows = parse_solved(html)
    return SolvedList(kind=kind, total=total, rows=rows)
