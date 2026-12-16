"""Parser for the problem detail page (statement + captcha image)."""

from __future__ import annotations

import base64
import binascii

from ..htmltext import raw_text, text_of
from ..htmlutil import classes_of, first, iter_nodes, parse_html
from .models import PROGRAM_ID_RE, TIME_LIMIT_RE, ProblemDetail


def _decode_captcha_png(src: str) -> bytes | None:
    payload = "".join(src.split(",", 1)[1].split())
    payload += "=" * (-len(payload) % 4)  # server omits padding sometimes
    try:
        return base64.b64decode(payload, validate=True)
    except (binascii.Error, ValueError):
        return None


def parse_problem_detail(html: str) -> ProblemDetail:
    root = parse_html(html)
    id_match = PROGRAM_ID_RE.search(text_of(root))
    time_match = TIME_LIMIT_RE.search(text_of(root))

    ribbon = first(root, lambda n: "ribbon" in classes_of(n))
    card = first(root, lambda n: n.attrs.get("id") == "j_id_6l") or root
    title_node = first(
        card,
        lambda n: n.tag == "div"
        and classes_of(n) == {"ui", "label"}
        and text_of(n)
        and not text_of(n).startswith(("ProgramID", "Max Execution")),
    )
    paragraphs = [text_of(n) for n in iter_nodes(card) if n.tag == "p" and text_of(n)]
    pre_blocks = [
        raw_text(n) for n in iter_nodes(card) if n.tag == "pre" and raw_text(n)
    ]
    if pre_blocks:
        paragraphs.append("Example program:\n" + "\n".join(pre_blocks))

    captcha_png: bytes | None = None
    captcha_present = False
    for node in iter_nodes(root):
        if node.tag != "img":
            continue
        src = node.attrs.get("src", "")
        if src.startswith("data:image/png;base64,"):
            captcha_present = True
            captcha_png = _decode_captcha_png(src)
            break

    return ProblemDetail(
        program_id=int(id_match.group(1)) if id_match else None,
        title=text_of(title_node) if title_node is not None else "",
        set_title=text_of(ribbon) if ribbon is not None else None,
        time_limit_ms=int(time_match.group(1)) if time_match else None,
        statement="\n\n".join(paragraphs),
        captcha_present=captcha_present,
        captcha_png=captcha_png,
    )
