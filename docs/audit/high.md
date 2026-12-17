# Audit findings — HIGH

[← index](README.md)

## [HIGH] `--save-only` with no code posts an empty solution and can overwrite the saved code

**Location:**
- `skillrack/cli/solver_cmds.py:107-108`
- `skillrack/solver/api.py:26-40`
- `skillrack/solver/payload.py:42-69`

**Execution trace:**
1. User runs `problems solve --level 2 --program-id 9862 --save-only`
   without `--file`/`--code`.
2. `_solve_inner` → `_read_inputs` (`solver_cmds.py:86-90`): neither file nor
   literal → `code = None`.
3. `_submit` line 108: `solver.save_solution(client, editor, code or "", language)`
   → `""`.
4. `save_solution` first calls `post_snapshot(..., "")`, which posts
   `txtCode=""` (`payload.py:52-56`), then posts Save with `txtCode=""`
   (`api.py:33-40`).
5. If the server accepts it, the CLI's `"Saved" in text` check returns exit 0
   with no warning.

**Impact:** silent loss of the solution currently stored on the site for that
problem (the snapshot may persist the empty body even before Save).
`run_solution` protects itself with “free editor run needs code=”; Save does
not.

**Fix direction:** refuse Save when `code is None`, or default to
`editor.initial_code`; validate non-empty before posting.

## [HIGH] Auth/network failures during session re-establishment escape the CLI error guards

**Location:**
- `skillrack/cli/context.py:62,71,84`
- `skillrack/cli/main.py:49`
- `skillrack/cli/account_cmds.py:20,40`
- `skillrack/cli/problem_show_cmd.py:17,64`
- `skillrack/cli/solution_cmds.py:14`
- `skillrack/cli/solver_cmds.py:39`

**Execution trace:**
1. Cached cookies have expired and the stored password is rejected (or the
   network is down).
2. `guarded` calls `require_client()` **before** its `try` (`context.py:62`);
   `require_client` → `session_client` → `session.ensure_session` →
   `authenticate` → `RejectedLogin`/`AuthError`.
3. The same pre-`try` call exists in `open_editor_guarded` (`:84`), `main`
   before interactive mode (`main.py:49`), `cmd_whoami`/`cmd_profile_show`
   (`account_cmds.py:20,40`), and `watch_session(require_client(), …)` in
   show/solve/solution.
4. Additionally `session.save_cookies(http_client)` (`context.py:71`) runs
   after the `try`; an `OSError` (read-only/full config dir) escapes after a
   *successful* command.

**Impact:** a raw traceback instead of the intended “not logged in — run
‘login’ first”; affects every subcommand. No data loss.

**Fix direction:** acquire the client inside the guarded `try` (or make
`require_client` return `None` on `AuthError`), and keep cookie persistence
inside the same handler.
