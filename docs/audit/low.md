# Audit findings — LOW

[← index](README.md)

## [LOW] `print(fail(...))` prints the exit code “1” to stdout

**Location:** `skillrack/cli/interactive_solve.py:31,86`

**Execution trace:** `fail()` writes the message to stderr and returns `1`;
`print()` then emits `1` on stdout.

**Impact:** a stray `1` line in interactive output.

**Fix direction:** call `fail(...)` without wrapping it in `print`.

## [LOW] `text_of` unescapes entities twice

**Location:** `skillrack/htmltext.py:38` (with `skillrack/htmlutil.py:24`,
`convert_charrefs=True`)

**Execution trace:** `HTMLParser` already decodes `&amp;` in text data;
`text_of` runs `unescape` again. Verified: source `a &amp;amp; b` → `'a & b'`,
but the browser-visible text is `a &amp; b`.

**Impact:** literal entity text in statements/titles/code examples is
corrupted.

**Fix direction:** drop the extra `unescape` (keep the whitespace collapse).

## [LOW] Time-analysis parser falls back to an unrelated table when the target table is empty

**Location:** `skillrack/stats/score.py:40-46`

**Execution trace:** `rows_where(target)` returns `[]` both when the target
`tbody` is absent and when it exists but is empty; the `or` then selects the
first `*_tbl_data` table. Verified with synthetic HTML: empty
`timeconsumingqnstbl` + another `tbl_data` → the other table's rows are
returned as `TimeRow`s.

**Impact:** a no-result query can report unrelated table rows as
time-consuming questions.

**Fix direction:** only fall back when the target table is absent, not when it
is present-but-empty.

## [LOW] Problem pagination can loop forever when the paginator reports `rows:0`

**Location:** `skillrack/problems/paging.py:61-77`

**Execution trace:** `rows = info[0]` may be `0`; `first += rows` never
advances and the `first > 0` duplicate guard never fires. If the server
returns items for `rows=0`, the generator yields the same page forever.

**Impact:** hang/CPU loop on a malformed paginator configuration.

**Fix direction:** treat `rows <= 0` as `len(items)` or raise `ProblemsError`.

## [LOW] `forget_file` hides permission errors, so logout misreports state

**Location:** `skillrack/config.py:117-124`; `skillrack/cli/auth_cmds.py:125-134`

**Execution trace:** `unlink()` raises `OSError` (e.g., read-only config dir)
→ `forget_file` returns `False` → `cmd_logout` prints “no cached session”.

**Impact:** misleading “nothing to remove” message while the cookie file
remains.

**Fix direction:** distinguish `FileNotFoundError` from other `OSError`s and
report the failure.

## [LOW] `http_download` opens the destination before checking the HTTP status

**Location:** `skillrack/updater/fetch.py:17-25`

**Execution trace:** the `with` chain enters `dest.open("wb")` before
`response.raise_for_status()`; a 404 leaves an empty/partial file.
`install_artifact` cleans it in `finally`, but the helper itself leaks it.

**Impact:** stray partial artifact for any other caller on failure.

**Fix direction:** check the status before opening the destination (or unlink
on failure).

## [LOW] Watch worker lifecycle leaks after timeouts

**Location:** `skillrack/watch/facade.py:91-99,109-119`

**Execution trace:** `stop()` joins for 30 s, then sets `_thread = None` even
if the worker is still alive (a proxied call may run up to 300 s), so it can
never be joined again. `_call()` raises on a 300 s timeout but leaves the
queued command in the queue; it executes later and its result/exception is
never consumed.

**Impact:** a leaked browser/worker thread and out-of-order execution after a
timeout.

**Fix direction:** keep the thread reference until it actually exits;
drain/mark the timed-out queued item cancelled.

## [LOW] Uncaught input/persistence errors in the login path

**Location:**
- `skillrack/cli/auth_cmds.py:42,100-117`
- `skillrack/credentials/store.py:67-70,107`

**Execution trace:** `login < /dev/null` → `input()` raises `EOFError`; or
keyring stores the password but the config dir is unwritable →
`remember_username` → `write_json_private` raises `OSError`. `cmd_login`
catches only credential-store exceptions.

**Impact:** traceback instead of a clean message (the password may already be
stored).

**Fix direction:** catch `(EOFError, OSError)` and report.

## [LOW] Dead code

**Location:**
- `skillrack/partial.py:55-59` (`progresspanel_text`)
- `skillrack/credentials/file_backend.py:49-50` (`exists`)

**Execution trace:** grep over the whole repo finds no callers for either
(not even tests).

**Impact:** dead public surface that can silently drift from the live
parsers.

**Fix direction:** remove them or wire them into the callers they were meant
for.

## [LOW] Duplicated parsing logic

**Location:**
- `skillrack/session/account.py:54-56` vs
  `skillrack/session/profile_parse.py:38-40` (identical identity regex)
- `skillrack/session/resume_parse.py:26-27` `_classes` duplicates
  `htmlutil.classes_of`

**Execution trace:** the same account-header regex is compiled in two
modules; a page-format change must be fixed twice.

**Impact:** silent divergence between `whoami` identity parsing and profile
parsing.

**Fix direction:** share one constant/helper.

## [LOW] Stale generated version file shadows the real version

**Location:** `skillrack/_version.py:2` (`0.2.1`) vs `pyproject.toml:3`
(`0.2.3`); resolution in `skillrack/version.py:32-36`

**Execution trace:** `_version.py` is gitignored/generated but present in the
tree; `get_version()` prefers it over distribution metadata and
`pyproject.toml`. Verified at runtime: `0.2.1`.

**Impact:** `--version` and `update --check` compare against the wrong current
version in dev/install trees until restamped.

**Fix direction:** re-run `scripts/stamp_version.py` or delete the stale
generated file.

## [LOW] Installers extract archives without the updater's path/link validation

**Location:** `scripts/install.sh:57` (`tar -xzf`), `scripts/install.ps1:42`
(`Expand-Archive`)

**Execution trace:** the archive is SHA-verified against `SHA256SUMS`
downloaded from the **same** release, then extracted with plain
tar/PowerShell. Unlike `skillrack/updater/archive.py:30-67`, member paths,
symlinks and special files are not validated.

**Impact:** defense-in-depth gap: a compromised release artifact can write
outside the staging directory (requires release compromise, not a remote
attacker).

**Fix direction:** filter/validate members before extraction (reuse the
updater's logic).

## [LOW] `stats mcq --view N` assumes the exam list is single-page

**Location:** `skillrack/stats/mcq.py:128-140`

**Execution trace:** it GETs the list and immediately posts
`exam:tbl:<row>:j_id_40`; no pagination. `docs/05-profile-stats.md:107` notes
the table is not paginated “at this size”, implying it can grow.

**Impact:** once the list paginates, rows beyond page 1 resolve to no
component and the command silently returns an empty detail.

**Fix direction:** paginate like `stats/code.py` before posting the row's View
button, or validate `row_index` against `parse_mcq_list`.

## [LOW] Lesson menu offers “Solve” for an already-completed chapter

**Location:** `skillrack/cli/interactive_problems.py:49-62`

**Execution trace:** for `program_set.status == "completed"` it prints a
note, loads the summary detail, then still offers `Solve (real run)`;
choosing it reaches `open_editor`, which raises “chapter already completed
(summary view)”.

**Impact:** a guaranteed error path in the menu.

**Fix direction:** omit the Solve choice when the chapter is completed.
