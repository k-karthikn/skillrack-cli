# 13 — Code quality rules (apply to every edit)

Rules recorded after the 2026-12-16 audit. Behaviour must not change: offline
tests (`python -m unittest discover -s tests -q`) stay green and live JSF
payloads keep the same values/ids. Keep every file ≤ ~150 lines.

## 1. No dead code

- Remove unused imports, variables, parameters, and private helpers.
- No back-compat aliases/shims (`_form_values = form_values`) or stale
  re-exports unless a test or documented caller needs the name. Check with
  grep before deleting a public name.
- Don't keep a module purely to forward to another one.

## 2. Don't duplicate boilerplate

- CLI commands that open `require_client()` + catch `SkillrackError`/`AuthError`
  + `fail(...)` use the shared guarded helper in `cli/context.py`.
- Editor/solution/solver commands share one helper for `open_editor` +
  exception handling + `save_cookies`.
- `final_button` / `mirror_after` live in one place (`watch/mirror.py` or
  `site_mirror.py`); CLI wrappers must not reimplement the logic.
- Shared form parsing, ViewState extraction, and table-cell scraping belong
  in the shared helper module, not copy-pasted per parser.

## 3. No over-engineering

- No one-call wrappers, pass-through classes/methods, or single-use
  indirection. A function should earn its line count by reuse or clarity.
- Prefer plain functions and dataclasses; no class just to hold statics.

## 4. Centralize brittle constants

- JSF component IDs (`form:field`, `:j_idt…`), routes, and URLs go in named
  module constants (`# JSF component ids (live-verified)`), never repeated
  string literals scattered through functions.
- Magic timeouts, poll intervals, viewport sizes, and pause durations become
  named constants (e.g. `MIRROR_PAUSE_S = 0.25`).
- Do not alter the literal values — they match the live site.

## 5. Never swallow errors silently

- Best-effort/watch code may continue on failure, but must log or warn with
  context (`warnings.warn` or the module logger) instead of `except: pass`.
- Catch specific exception types where practical; keep existing warning
  behaviour that tests assert (e.g. `_final_button` warns to stderr and
  continues).
- Never log/print secrets (passwords, cookie values).

## 6. Style & consistency

- Imports at the top of the file in stdlib / third-party / local groups;
  `TYPE_CHECKING` imports for annotations only; no inline or bottom imports
  unless a documented circular-import reason exists.
- Line length ≤ 88–100; one statement per line.
- Use `dict()`/`list()` literals, `zip(..., strict=True)` when lengths must
  match, and no ambiguous single-letter names such as `l` (E741).
- Avoid redundant `if/else` returns (`x if cond else y`) and capture loop
  variables explicitly in closures (`functools.partial` or default arg).
- Match the surrounding module's naming and docstring style.
- Keep files ≤ ~150 lines and functions ≤ ~40 lines; split by concern
  (e.g. mixins, shared helpers) instead of appending.

## 7. Verification

```sh
.venv/bin/python -m unittest discover -s tests -q
uvx ruff check skillrack tests scripts
uvx vulture skillrack --min-confidence 80
```

Run tests after every batch; keep ruff/vulture clean for the rules above.
