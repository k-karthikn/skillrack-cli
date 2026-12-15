"""Text surgery for placing a payload inside what the editor already holds.

Used by ``easy_formats.compose``: find the editor's opening signature, insert a
payload at a ``// Write your code here`` marker, or fill an empty
``{ }`` / ``pass`` body. Pure string work -- no site state, no I/O.
"""

from __future__ import annotations

import re

EMPTY_BRACE = re.compile(r"\{\s*\}")
COMMENT_STARTS = ("#", "//", "/*", "*")
PASS_WORDS = {"pass", "..."}


def leading(line: str) -> str:
    """The whitespace a line starts with."""
    return line[: len(line) - len(line.lstrip())]


def indent(text: str, prefix: str) -> str:
    """Prefix every non-blank line; blank lines stay blank."""
    return "\n".join(prefix + line if line.strip() else ""
                     for line in text.splitlines())


def first_signature(initial: str) -> str | None:
    """The editor's opening signature, cut at the closing ``)`` of its params.

    Handles ``int f(int a) { // Write your code here`` and
    ``void p(Node n) {   }`` -- the point is only to compare it with a payload
    that might restate it (whole-function submissions).
    """
    for line in initial.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith(COMMENT_STARTS):
            continue
        open_at = stripped.find("(")
        if open_at == -1:
            return None
        depth = 0
        for index in range(open_at, len(stripped)):
            if stripped[index] == "(":
                depth += 1
            elif stripped[index] == ")":
                depth -= 1
                if depth == 0:
                    return stripped[: index + 1]
        return None
    return None


def has_empty_body(initial: str) -> bool:
    """Skeleton check: an empty ``{ }`` or a lone ``pass`` body."""
    if EMPTY_BRACE.search(initial):
        return True
    return any(line.strip() in PASS_WORDS for line in initial.splitlines())


def insert_at_marker(initial: str, code: str) -> str:
    """Insert ``code`` just after the line holding the 'your code' marker."""
    lines = initial.splitlines()
    for index, line in enumerate(lines):
        if "your code" in line.lower():
            body = indent(code.strip("\n"), leading(line)).splitlines()
            return "\n".join(lines[: index + 1] + body + lines[index + 1:])
    return initial


def inject_body(initial: str, code: str) -> str | None:
    """Fill the skeleton's empty body with ``code``; None when there is no slot."""
    match = EMPTY_BRACE.search(initial)
    if match:
        brace_line = initial.rfind("\n", 0, match.start()) + 1
        base = leading(initial[brace_line:])
        opening = initial.rfind("{", 0, match.start() + 1)
        filled = ("{\n" + indent(code.strip("\n"), base + "    ") + "\n" + base + "}")
        return initial[:opening] + filled + initial[match.end():]
    lines = initial.splitlines()
    for index, line in enumerate(lines):
        if line.strip() in PASS_WORDS:
            body = indent(code.strip("\n"), leading(line)).splitlines()
            return "\n".join(lines[:index] + body + lines[index + 1:])
    return None
