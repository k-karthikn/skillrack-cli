"""Answer-format handling: what the editor already holds decides the submission.

The editor is **not** always empty (`docs/02-problems.md`, contracts C1-C6). The
library posts ``txtCode=<code>``, which replaces the textarea, so submitting a
whole program into a skeleton can drop the signature, and submitting a bare
body into a pre-filled program can drop the scaffolding. Both fail the run.

So: classify the opened editor's ``initial_code`` and decide

* empty                              -> paste the payload
* ``// Write your code here`` marker  -> insert the payload at the marker
* function/class skeleton            -> payload restates the signature? as-is
                                        : merge the body into the skeleton
* pre-filled program / boilerplate   -> payload must be a whole program
                                        (main / ``if __name__``); otherwise
                                        refuse unless ``--allow-replace``

C4 is multifib (blanks, not code) and C6 ("Modify the given code") is already a
complete program, so both land in the last branch. Text surgery lives in
``easy_text``.
"""

from __future__ import annotations

import re

try:  # run as a script (user_scripts/ on sys.path)
    from easy_text import (  # noqa: F401  (re-exported for callers/tests)
        first_signature,
        has_empty_body,
        inject_body,
        insert_at_marker,
    )
except ImportError:  # imported as a module (user_scripts.easy_text)
    from user_scripts.easy_text import (  # noqa: F401
        first_signature,
        has_empty_body,
        inject_body,
        insert_at_marker,
    )

ENTRY_PATTERNS = (
    re.compile(r"\bint\s+main\s*\("),
    re.compile(r"\bvoid\s+main\s*\("),
    re.compile(r"\bstatic\s+void\s+main\s*\("),
    re.compile(r"\bpublic\s+static\s+void\s+main\b"),
    re.compile(r"^\s*def\s+main\s*\(", re.M),
    re.compile(r"^\s*if\s+__name__\s*==", re.M),
)


def _function_name(signature: str) -> str | None:
    """Function name preceding the parameter list in a signature line."""
    before = signature.split("(", 1)[0].strip()
    match = re.search(r"([A-Za-z_]\w*)\s*$", before)
    return match.group(1) if match else None


def _defines_function(code: str, name: str) -> bool:
    """True when ``code`` contains a full definition of function ``name``."""
    pattern = rf"\b{re.escape(name)}\s*\([^;{{}}]*\)\s*\{{"
    return re.search(pattern, code) is not None


class FormatRefused(RuntimeError):
    """The payload cannot be submitted safely into this editor as-is."""


def _norm(text: str) -> str:
    return " ".join(text.split())


def has_entry_point(code: str) -> bool:
    """True when the text is a whole program (main / module entry), not a body."""
    return any(pattern.search(code) for pattern in ENTRY_PATTERNS)


def classify(initial: str) -> str:
    """One of: empty | marker | skeleton | program."""
    text = initial or ""
    if not text.strip():
        return "empty"
    if "your code" in text.lower():
        return "marker"
    if not has_entry_point(text) and first_signature(text) and has_empty_body(text):
        return "skeleton"
    return "program"


def compose(initial: str, code: str, *, allow_replace: bool = False) -> tuple[str, str]:
    """Text to post for a free editor, plus a one-line note on what happened."""
    kind = classify(initial)
    if kind == "empty":
        return code, "pasted into the empty editor"
    # A payload that restates the editor's own signature is already a complete
    # function/class -- replacing is right; inserting would nest it in its braces.
    signature = first_signature(initial)
    compact = lambda text: "".join(text.split())
    if signature and compact(signature) in compact(code):
        return code, "payload carries the editor's signature (as-is)"
    if signature:
        editor_name = _function_name(signature)
        if editor_name and _defines_function(code, editor_name):
            return code, "payload defines the editor's function (as-is)"
    if has_entry_point(code):
        return code, f"replaced the pre-filled {kind} (payload is a whole program)"
    if kind == "marker":
        return insert_at_marker(initial, code), "inserted at the 'your code' marker"
    if kind == "skeleton":
        merged = inject_body(initial, code)
        if merged is not None:
            return merged, "merged the payload into the skeleton body"
    if allow_replace:
        return code, f"overwrote the pre-filled {kind} (--allow-replace)"
    raise FormatRefused(
        f"editor is pre-filled with a {kind} and the payload matches neither its "
        f"signature nor a whole program (main/__main__); refusing to clobber it "
        f"-- pass --allow-replace only if the payload really is complete"
    )
