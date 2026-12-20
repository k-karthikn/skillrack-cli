"""Level 1 (tutorials): course chapters and lesson pages.

Category -> course reuses pkglistform expand buttons; chapters are
rows ``j_id_4i:cttbl:<r>:j_id_4q`` (learning) / ``completedtbl:<r>:j_id_4z``
(completed, rendered tab only). Opening lands on tutorprogram.xhtml
gate or tutorprogramsummary.xhtml. Details: docs/06.
"""

from __future__ import annotations

import re

import httpx

from ..htmltext import html_to_text, text_of
from ..htmlutil import first, iter_nodes, parse_html
from .learn_text import panel_segments, pre_blocks
from .models import Chapter, ProblemDetail
from .nav import pick, post_button, set_page_html
from .parsers_detail import parse_problem_detail

CHAPTER_BUTTON_RE = re.compile(r"^j_id_4i:(cttbl|completedtbl):(\d+):j_id_(4q|4z)$")
TUTORPROGRAM_PATH = "/faces/candidate/tutorprogram.xhtml"
TUTORPROGRAMSUMMARY_PATH = "/faces/candidate/tutorprogramsummary.xhtml"
UNIT_SELECT_ID = "j_id_3o_input"
UNIT_SELECT_SOURCE = "j_id_3o"


def _ancestor_tr(node):
    current = node
    while current is not None:
        if current.tag == "tr":
            return current
        current = current.parent
    return node


def parse_chapters(html: str) -> list[Chapter]:
    root = parse_html(html)
    chapters: list[Chapter] = []
    for node in iter_nodes(root):
        if node.tag != "button":
            continue
        match = CHAPTER_BUTTON_RE.match(node.attrs.get("id", ""))
        if not match:
            continue
        row = _ancestor_tr(node)
        bold = first(row, lambda n: n.tag == "b")
        text = text_of(row)
        lang = re.search(r"Language:\s*([A-Za-z0-9+#]+)", text)
        units = re.search(r"Units:\s*(\d+)", text)
        chapters.append(
            Chapter(
                index=len(chapters),
                title=text_of(bold) if bold is not None else "",
                language=lang.group(1) if lang else None,
                units=int(units.group(1)) if units else None,
                status="learning" if match.group(1) == "cttbl" else "completed",
                button_id=node.attrs["id"],
            )
        )
    return chapters


def course_html(
    client: httpx.Client, category_index: int, track_index: int
) -> str:
    """Level-1 course page (category -> course expand chain)."""
    return set_page_html(client, 1, category_index, track_index)


def open_chapter(
    client: httpx.Client, category_index: int, track_index: int, chapter_index: int,
    *, html: str | None = None,
) -> tuple[Chapter, str]:
    """Open a chapter; return (chapter, lesson/summary HTML).

    ``html`` reuses an already-fetched course page (callers that had to
    parse it anyway), saving a duplicate GET.
    """
    page = html if html is not None else course_html(
        client, category_index, track_index
    )
    chapter = pick(parse_chapters(page), chapter_index, "chapter")
    lesson_html = post_button(
        client, page, chapter.button_id, TUTORPROGRAM_PATH,
        f"chapter {chapter_index}",
    )
    return chapter, lesson_html


def lesson_detail(html: str, chapter: Chapter) -> ProblemDetail:
    """Detail for an opened chapter (gate or completed-summary shape)."""
    if "capval" in html:
        detail = parse_problem_detail(html)
        if not detail.title:
            detail.title = chapter.title
        pres = pre_blocks(html)
        if pres:
            detail.statement = (
                f"{detail.statement}\n\nExample program:\n" + "\n".join(pres)
            ).strip()
        return detail
    # Completed summary: unit selector + lesson text, no captcha.
    root = parse_html(html)
    select = first(
        root,
        lambda n: n.tag == "select" and n.attrs.get("id") == UNIT_SELECT_ID,
    )
    title = chapter.title
    if select is not None:
        for node in iter_nodes(select):
            if node.tag == "option" and "selected" in node.attrs and text_of(node):
                title = text_of(node)
                break
    statement = panel_segments(html)
    if not statement:
        full_text = html_to_text(html)
        hint_at = full_text.find("Hint:")
        statement = (
            full_text[max(0, hint_at - 800): hint_at + 800].strip()
            if hint_at > 0 else full_text[-1200:].strip()
        )
    return ProblemDetail(
        program_id=None,
        title=title,
        set_title=chapter.title,
        time_limit_ms=None,
        statement=statement,
        captcha_present=False,
        captcha_png=None,
    )
