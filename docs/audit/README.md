# Code audit — 2026-12-17

Read-only architectural, logic and bug-hunting audit of the whole repository.
Findings are split by severity; nothing here was auto-fixed.

## Scope & method

- Mapped the repository structure, entry points and cross-module dependencies.
- Read every Python source file in `skillrack/` (110 modules, ~9.6k lines),
  plus `scripts/`, `packaging/`, `examples/`, `user_scripts/`, both installers
  (`install.sh`, `install.ps1`) and the CI/release workflows.
- Traced execution paths end-to-end across module boundaries (CLI → facade →
  `session/`, `problems/`, `solver/`, `stats/`, `leaderboards/`, `medals/`,
  `watch/`, `updater/`) and verified suspicions against the docs and tests.
- Ran the existing suite read-only (no bytecode, no pytest cache):
  **267 tests pass**, so every finding lies in a path the tests do not cover.
- `lab/` is gitignored experimental scratch and was excluded.
- No files were modified, created or deleted during the audit itself
  (`git status` was clean).

## Results

| Severity | Count | File |
|---|---|---|
| CRITICAL | 0 | none found |
| HIGH | 2 | [high.md](high.md) |
| MEDIUM | 4 | [medium.md](medium.md) |
| LOW | 14 | [low.md](low.md) |

## System health summary

The codebase is well-factored and the read-only parsing layers are heavily
tested, but risk concentrates in three places:

1. **`skillrack/cli/context.py` (and every command that acquires a client)** —
   session establishment and cookie persistence sit *outside* the error
   guards, so an expired session plus a rejected password or a network blip
   produces a traceback across all subcommands.
2. **`skillrack/updater/` (`stage.py`, `apply.py` + `cli/update_cmds.py`)** —
   clean module boundaries on the happy path, but `UpdateError` is the only
   exception type the CLI expects while `httpx.HTTPError`, `LayoutError`,
   `ManifestError` and `OSError` cross the same boundary.
3. **`skillrack/medals/fetch.py`** (with `problems/learn_harvest.py` as
   runner-up) — server-returned state (rotated ViewState, current `txtCode`)
   is obtained but not carried forward, so multi-step scans depend on the
   server tolerating stale state.

The strongest single defect is the unguarded `--save-only` path: it can
destroy existing site-side work rather than merely crash.
