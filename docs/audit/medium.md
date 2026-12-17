# Audit findings — MEDIUM

[← index](README.md)

## [MEDIUM] Updater lets non-`UpdateError` exceptions escape the CLI

**Location:**
- `skillrack/updater/stage.py:76,91`
- `skillrack/updater/apply.py:55-57,69-93`
- `skillrack/updater/manifest.py:32-45`
- `skillrack/cli/update_cmds.py:39-61`

**Execution trace:**
1. `cmd_update` wraps everything in `except UpdateError` only
   (`update_cmds.py:60`).
2. `updater.update` → `install_artifact` → `download(...)` = `http_download`
   raises `httpx.HTTPError` on any network/HTTP failure (`stage.py:76`,
   `fetch.py:17-25`).
3. `os.rename(staging, target)` can raise `OSError` (`stage.py:91`).
4. `layout.set_current(...)` raises `LayoutError` (`apply.py:92`), and
   `platform_key()` raises `ManifestError` on an unsupported platform
   (`apply.py:57`, `manifest.py:45`).

**Impact:** update/check crashes with a traceback instead of a clean failure
message. The install directory stays consistent (staging is cleaned in
`finally`), but the user gets a stack trace.

**Fix direction:** normalize these into `UpdateError` at the updater boundary,
or catch `(UpdateError, ManifestError, LayoutError, OSError, httpx.HTTPError)`
in `cmd_update`.

## [MEDIUM] Medals multi-page scan discards each response's ViewState and reuses the first one

**Location:**
- `skillrack/medals/fetch.py:52-56` (returns only rows)
- `skillrack/medals/fetch.py:59-80` (`_fetch_students`)
- `skillrack/medals/fetch.py:141-144`

**Execution trace:**
1. `medals --students` with no `--page` → `_fetch_students`.
2. It loops `_student_page(..., view_state, ...)` passing the **same**
   `view_state` from the initial GET every iteration.
3. `_student_page` calls `post_page`, which returns
   `(fragment, latest_view_state)`, but line 52 binds it to `_` and throws the
   new state away.
4. Compare every other pager that threads it: `problems/paging.py:77`,
   `stats/code.py:59`. JSF rotates ViewState (`docs/ARCHITECTURE.md:53-59`);
   the medals test fixture even returns `VS2` (`tests/test_medals.py:26`).

**Impact:** only the first page post is guaranteed current. The scan works
while the server tolerates the initial ViewState (docs claim one clean
962-row scan), but it cannot recover once the view rotates/expires, and pages
2+ may serve a stale view.

**Fix direction:** return the new ViewState from `_student_page` and feed it
into the next request.

## [MEDIUM] Unit harvest posts the initially selected unit's code on every switch

**Location:** `skillrack/problems/learn_harvest.py:114-125`

**Execution trace:**
1. Lines 114-117: `selected` is the unit selected on the summary page;
   `lessons[selected.value]` stores its code.
2. Loop 119-125 calls
   `_switch_unit(..., lessons[selected.value].code, view_state)` for **every**
   unit.
3. The returned fragment is parsed into `lessons[unit.value]`, but the
   variable used as “current code” never updates.
4. `docs/06-programs-courses.md:217` specifies the switch payload carries the
   **current** `txtCode`.

**Impact:** from the second switch onward the server receives unit 1's code
while switching to unit N. If the server preserves/merges the posted editor
body (as the documented payload contract implies), harvested code for later
units can be wrong or user edits lost.

**Fix direction:** keep a `current_code` variable, initialize it from the
selected lesson, and update it from each returned fragment before the next
switch.

## [MEDIUM] Interactive fill-in-the-blanks solve requires a solution file it then discards

**Location:** `skillrack/cli/interactive_solve.py:42-57`

**Execution trace:**
1. `_select_source` prompts/reads `Solution file path` at lines 42-50 for
   every editor kind.
2. Only afterwards, line 51 checks `editor.kind == "multifib"` and returns
   `(None, blanks)` — the file contents are never used.
3. Even with `--blanks` preset, the user must still provide a readable file
   path.

**Impact:** multifib solving in interactive mode is blocked unless the user
supplies an arbitrary readable file.

**Fix direction:** branch on `editor.kind` first; for multifib only collect
blanks (preset or prompt) and never read a solution file.
