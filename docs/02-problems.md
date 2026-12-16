# Step 2 — Problems / Practice (list → detail → solver)

Status: **mapped (works)**. List/detail/solver flows reproduced end-to-end.
Captcha gate is real (image arithmetic), decoded locally with an exact bitmap lookup; unknown cases fall back to a human.

## Hierarchy

```
Programming  (/faces/candidate/trackshome.xhtml)
  └─ Level 1..6, Prime
       └─ Category row  --[Show]--> tracks
            └─ Track row --[Show]--> program sets (SETxxx cards)
                 └─ Set card --[View]--> problem list
                      └─ Problem card --[Solve]--> problem detail
                           └─ --[Proceed to Solve + captcha]--> solver/editor
                                └─ Run (Ajax) -> result; on success -> Proceed Next -> list
```

## Key URLs

| Page | URL | Notes |
|---|---|---|
| Programming home (levels) | `/faces/candidate/trackshome.xhtml` | top-level menu |
| Level 1 (Learn) | `/faces/candidate/lev1.xhtml` | |
| Level N (2–6) | `/faces/candidate/codeprogramgroup.xhtml?gt=CODETRACK&lev=N` | track list + drill-down (Prime `lev=100` exists on site but is **not supported** by the CLI — removed per manual-test plan) |
| Problem list / detail / solver | `/faces/candidate/codeprogram.xhtml` | **same URL** for list, detail, solver; state via JSF POST |
| Track leaderboard | `/faces/candidate/leaderboardtrack.xhtml?RT=CODETRACK` | |

## Drill-down (all JSF POST, server-rendered)

Everything below is a form POST to the same page with `jakarta.faces.ViewState` and the clicked component id.

1. **Level → tracks** (`codeprogramgroup.xhtml?gt=CODETRACK&lev=2`). Category row has **Show** button `pkglistform:cttbl:<row>:j_id_41` (form `pkglistform`).
2. **Track → sets**. Track **Show** is `pkglistform:j_id_49:<row>:j_id_4h`. Renders SET cards in form `cttbl`, e.g.:
   - `KICKSTART SET001` (All, 40 challenges) — View `cttbl:0:j_id_4u`
   - `KICKSTART SET002` (All, 25) — `cttbl:1:j_id_4u`
   - `KICKSTART SET003` (All, 35) — `cttbl:2:j_id_4u`
3. **Set → problem list**. View POST loads `/faces/candidate/codeprogram.xhtml`. PrimeFaces datagrid of cards in form **`pcform`**. Each card:
   - `<b>Title (Id-7864)</b>`
   - `Solved By <n> Users`
   - **Solve** button `pctbl:<row>:j_id_5w`
4. **Problem detail**. Solve POST renders (same URL) form **`code`**:
   - `ProgramID- <id>`, title, statement, `Max Execution Time Limit: 4000 millisecs`
   - captcha: text input `capval` (maxlength 10) + inline base64 PNG `<img id="j_id_75" src="data:image/png;base64,...">`
   - **Proceed to Solve the Program** `proceedbtn` (submit)

## Captcha gate (important)

- Trigger: clicking **Proceed to Solve the Program** with wrong/empty `capval`.
- Error shown: `Error Incorrect Captcha Value`.
- Captcha is a small **arithmetic PNG** rendered inline as `data:image/png;base64,...` (no external URL, no audio). Examples seen: `70+10=`, `64+20=`.
- The PNG also contains the user's id as background noise; the actual challenge is the `<a> <op> <b>=` line.

### Decoding (bitmap 2026-12-16)

```sh
echo "<BASE64>" | uv run python scripts/solve_captcha.py -   # prints answer, or exits 1
uv run python scripts/benchmark_captcha.py CAPTCHA_DIR        # labelled corpus scorecard
```

Single source of truth: `skillrack/solver/captcha.py`; decoder is
`skillrack/solver/captcha_bitmap.py` (Pillow only). Native PNGs are 350x50,
two-color, fixed pixel font: line 1 is `<roll>@vec` noise, line 2 is `A+B=`.
Crop bottom 45% -> tight bbox -> column runs -> exact lookup in 12 embedded
glyph bitmaps (`0-9`, `+`, `=`) -> strict `A+B=` check. Any unknown glyph,
changed layout, resized screenshot or invalid PNG returns `None` (never a
guess) and falls back to the saved-PNG manual prompt.

Verified on 120 saved native captchas: 120/120 exact (~0.5 ms mean; the old
tesseract consensus baseline was 117/120 at ~2.8 s mean and has been removed).
Offline: `tests/test_captcha_bitmap.py`. Live: earlier 5 saved samples solved
5/5, 0 wrong. Live online 2026-12-16: 5 fresh read-only decodes + 1 captcha
submitted to program 7864, site accepted and opened `free` editor (no code run
or solution submitted). `scripts/benchmark_captcha.py` scores a labelled
corpus and exits 1 on any wrong answer.

### CLI implication

- Listing/detail scraping is straightforward (parse HTML).
- Entering the solver requires solving the captcha. Full unattended bypass is not appropriate; prefer a human-in-the-loop (show image / prompt) or a local bitmap decoder with fallback to manual.
- Fallback is non-fatal (2026-12-15): on decode failure the raw PNG is saved first
  (`--captcha-out PATH`, else `--captcha-dir DIR`/`$SKILLRACK_CAPTCHA_DIR`/
  `captcha-shots/`, unique `captcha-<id>-<timestamp>.png`), the CLI/interactive
  prompt shows path + folder and asks up to 3 times for the numeric answer
  (blank/EOF/non-TTY skips), and if skipped raises `solver.CaptchaRequired`
  (subclass of `SolverError`) carrying `image_path`/`directory`/`program_id`.
  CLI prints the path with exit 1 (no traceback); interactive returns to the
  menu; library callers catch it and retry with `captcha_answer=` or pass a
  `captcha_prompt` callback (`CaptchaChallenge(png, image_path, directory,
  program_id)`). Missing Pillow simply degrades to this fallback.
  `problems show` also accepts `--captcha-out`/`--captcha-dir` to save the
  detail PNG directly.

## Solver / editor / Run

After correct captcha POST, the solver loads (same URL, no `capval` present).

### Form / fields (`code`)

| name/id | kind | purpose |
|---|---|---|
| `txtCode` | hidden textarea (synced) | source code submitted |
| `ctracktxtCode` | Ace editor div | visible editor (`ace.edit('ctracktxtCode')`, global `txtCode`) |
| `langs_input` | select | language. Values: `2`=C (gcc 8.x), `9`=CPP23, `1`=Java 21, `7`=Python3 (3.12) |
| `customtc_input` | checkbox (styled) | enable custom test case |
| `j_id_bt` | textarea | custom input (shown when customtc on) |
| `j_id_bv` | textarea | custom expected output (shown when customtc on) |
| `j_id_bf` | button (ajax) | **Save** |
| `j_id_bg` | button (ajax) | **Run** |
| `showbtn` / `hidebtn` | buttons (JS) | View/Hide Solution (`showSolution()`) |
| `j_id_co` | button | Go Full Screen |
| `snappoll` | PrimeFaces Poll | periodic autosave/snapshot of `txtCode` (ajax) |
| `j_id_9c` | PrimeFaces Poll | result poll (every 5s) after Run |
| `jakarta.faces.ViewState` | hidden | required on every POST/Ajax; changes over time |

### Captcha -> solver POST (full page POST)

```
POST /faces/candidate/codeprogram.xhtml
content-type: application/x-www-form-urlencoded

capval=84&proceedbtn=&code_SUBMIT=1&jakarta.faces.ViewState=...
```

### Run (Ajax, PrimeFaces partial)

Request:
```
jakarta.faces.partial.ajax=true
jakarta.faces.source=j_id_bg
jakarta.faces.partial.execute=txtCode langs customtcpanel j_id_bg
jakarta.faces.partial.render=progresspanel srmsg
j_id_bg=j_id_bg
langs_input=2
txtCode=<urlencoded source>
code_SUBMIT=1
jakarta.faces.ViewState=...
(+ when custom enabled: customtc_input=on&j_id_bt=<input>&j_id_bv=<expected>)
```

Immediate response: XML partial-response updating `srmsg` (Growl) and `progresspanel` to "Please wait..." and starting poll `j_id_9c` (`frequency:5`, executes/renders `j_id_9c -> progresspanel,hintsoln`).

Poll response (terminal) updates `progresspanel` with the result.

### Result formats (observed)

- **Success (real tests):** `Great! Your code has passed. SUCCESS Congratulations! Your Code has passed.` + **Proceed Next** button (`j_id_9i`). On click returns to problem list (solved problem removed from list).
- **Custom test passed:** `Custom test case has passed. SUCCESS You have executed a custom test case. Kindly un-check "Run with a custom test case (Input/Output)" to execute challenge test cases.`
- **Wrong answer:** panel `Code did not pass the execution` with `Input:` / `Expected Output:` / `Your Program Output:` blocks.
- **Compile/runtime error:** panel `Code did not pass the execution` followed by compiler stderr (e.g. gcc error lines).

### Save (Ajax)

```
jakarta.faces.source=j_id_bf
jakarta.faces.partial.execute=txtCode j_id_bf
jakarta.faces.partial.render=srmsg
```
Response Growl msg: `Code Saved Successfully!!`

### Custom test case toggle (Ajax)

```
jakarta.faces.source=customtc  (behavior event valueChange/change)
jakarta.faces.partial.execute=customtc
jakarta.faces.partial.render=customtcpanel
```
Renders `j_id_bt` (input) and `j_id_bv` (expected output) textareas.

### View Solution

Client-side toggle only: `showSolution()` shows `#solndiv` and toggles show/hide buttons. (Solution content visibility depends on track/problem permissions; observed tab headers `C Java Python3 CPP23`.)

## Important implementation gotchas (proved)

1. **Ace <-> textarea sync (`cs()`):** on Run/Save the page calls `cs()`. It compares whitespace-stripped lengths of Ace editor (`txtCode` global / `ace.edit('ctracktxtCode')`) and `#txtCode` textarea. If editor is >30 chars longer than textarea it **resets the editor from the textarea** (anti-desync guard). Therefore, to programmatically submit code: set **both** `txtCode` Ace session value and `#txtCode` textarea value to the same new code, then trigger Run. Doing it in one synchronous block before click is safest.
2. **`snappoll` resets code:** periodic poll executes/renders `txtCode` (server snapshot). Stop polls (`PrimeFaces.widgets.<name>.stop()`) before programmatic edits/runs, or re-apply code immediately before clicking Run.
3. **Result is async:** Run returns "Please wait..." and a 5s poll (`j_id_9c`) updates `progresspanel` until terminal result. CLI must poll/wait for a terminal state.
4. **No separate "Submit" in this track:** evaluation happens on **Run**; success shows **Proceed Next**. (Other tracks/problem types may differ — confirm when mapping them.)
5. **ViewState is mandatory and rotates;** always use the latest value from the current DOM/last partial-response.

### Non-KICKSTART verification (Cognizant CTS sample)

Verified 2026-12-13 in `COGNIZANT CTS - 35 PROGRAMS`, ProgramID 6695, “Function deleteDuplicate - CTS PATTERN” (C, `langs_input=2`). The detail/editor flow still uses form `code`, `capval` + `proceedbtn`, `ctracktxtCode`/`txtCode`, Save `j_id_bf`, and Run `j_id_bg`. The problem is a C function debugging task and explicitly does not require `main()`.

- Save returned HTTP 200 (`text/xml;charset=UTF-8`).
- Run produced the same success text documented above: `Great! Your code has passed. SUCCESS Congratulations! Your Code has passed.`
- Success exposed **Proceed Next** `j_id_9i` and **Back To Challenges List** `j_id_62`.
- Clicking `j_id_9i` returned to `/faces/candidate/codeprogram.xhtml`; ProgramID 6695 was no longer listed, and ProgramID 6696 was the remaining visible challenge in this account’s Cognizant CTS list.
- This confirms Run = evaluate/complete for this C CTS sample. Its failure path and other specialized non-KICKSTART tracks were not tested.

Raw result summary: `.playwright-cli/2026-12-13-cognizant-6695-result.json`.

### InfyTQ sample (editor mapped; Run not tested)

Read-only path opened `InfyTQ SET 001` → ProgramID 8854, “Pronic Integers in N” (standard input/output problem). The detail page requires an arithmetic CAPTCHA. After user approval, the local image was visually read as `21+1=` after the helper’s first pass failed; submitting 22 opened the editor. The prompt takes `N` up to `10^20` and prints pronic values from consecutive substrings in order.

- Editor form `code` posts to the same `codeprogram.xhtml`; fields include `langs_input`, `txtCode`, `j_id_bf` Save, and `j_id_bg` Run.
- Ace editor is `ctracktxtCode`, initially `#Your code below`; hidden `txtCode` matches it.
- The track card describes Java and Python 3, but this program’s language selector rendered only `7` = `Python3 (3.12)`.
- Run/Save behavior for this InfyTQ sample has not been tested; no code was entered, saved, or run.

Raw captures: `.playwright-cli/2026-12-13-infyTQ-8854-detail-gate.json` and `.playwright-cli/2026-12-13-infyTQ-8854-editor.json`.

## CLI (read-only browsing implemented, httpx)

Engine decision (2026-12-13): **httpx core**. The whole drill-down above is
plain form POSTing — replaying each page's form with its latest
`jakarta.faces.ViewState` plus the clicked button id, POSTed to the form's
own `action`, works without executing JavaScript. Verified live end-to-end
(Level 2 → KICKSTART category → Recursion track → set → list → detail),
including the `viewexpire.xhtml` stale-view guard and the Level 1 Learn-page
exception (`lev1.xhtml` has no category datagrid). Playwright stays the
mapping/evidence tool, and the fallback for anything JS-only.

Implemented in the `skillrack/problems/` package + `problems` subcommands.
List pagination (PrimeFaces datagrid, 10/page): page-change posts carry
`<id>_pagination=true`, `<id>_skipChildren=true`, `<id>_first`, `<id>_rows`
(source/execute/render = datagrid id, space-joined render);
`list_problems` aggregates **all** pages by default (`--page N` for one
0-based page), and detail/editor resolution searches across pages.
Level 1 (Learn/tutorials) is supported for browsing: `--level 1` routes
categories/tracks through `gt=CODETUTOR` (same expand buttons), `sets`
lists course **chapters** (Currently Learning + Completed rows), and
`list`/`show` open the chapter lesson (`tutorprogram.xhtml` captcha gate
for in-progress chapters, completed-summary page otherwise). Tutor
*solving* is not wired yet. Catalogue crawler (`problems crawl`, pattern adapted from eiga-cli):
levels→categories→tracks→sets→all problem pages, deduped by ProgramID,
`--max-sets`/`--max-problems` caps (stop between sets), partial failures
recorded and reported (exit 1), complete crawls cached 15 min
(`~/.config/skillrack/cache/`, `--force` bypasses):

```sh
skillrack-cli problems levels
skillrack-cli problems categories --level 2
skillrack-cli problems tracks    --level 2 --category 0
skillrack-cli problems sets      --level 2 --category 0 --track 1
skillrack-cli problems list      --level 2 --category 0 --track 1 --set 0
skillrack-cli problems show      --level 2 --category 0 --track 1 --set 0 --program-id 9866 [--captcha-out captcha.png | --captcha-dir shots]
```

`show` prints ProgramID/set/title/time-limit/statement and can save the
captcha PNG for a human/decode assist (`--captcha-dir` defaults to
`$SKILLRACK_CAPTCHA_DIR` or `captcha-shots/`).

### Solver entry + Save/Run (implemented, `skillrack/solver/`)

```sh
# multifib (fill-in-the-blanks) editor -- verified live end-to-end:
skillrack-cli problems solve --level 2 --category 0 --track 1 --set 0 \
  --program-id 9862 --blanks "void,int N,N>0,N-1,N" \
  --custom-input "5" --custom-expected "1 2 3 4 5"      # custom test (safe)
skillrack-cli problems solve ... --blanks "..."          # real run (marks solved)
# free-code editor:
skillrack-cli problems solve ... --file solution.c [--save-only]
```

Live verification 2026-12-13 (KICKSTART PLUS Recursion, ProgramID 9862):
captcha bitmap decode → editor → custom toggle → custom Run passed; real Run passed
(9862 removed from the list). Hard-won httpx rules (browser capture diffed
against ours):

1. **PrimeFaces joins execute/render ids with SPACES** (`codeeditorpanel
   j_id_bj`), not commas. A comma-joined value is one bogus id server-side
   and the action silently no-ops (only a ViewState update returns).
2. **PF serializes the whole form on every partial post** — Run *and* poll
   bodies carry langs/blanks/custom fields, not just ViewState/SUBMIT.
3. Execute/render are lifted from each button's own `onclick` handler
   (ids differ per track: free `j_id_bf`/`j_id_bg`, multifib `j_id_bj`).
4. Checkbox value is `on` (not `true`); result poll `j_id_9c` renders
   `progresspanel hintsoln`.
5. Two editor shapes: free-code (`txtCode` textarea + Ace) vs multifib
   (`#multifibpanel` `<pre>` fragments + blank text inputs, no Save).
   The parser discovers either from the DOM.
6. Captcha decode: exact bitmap lookup (`skillrack/solver/captcha_bitmap.py`,
   Pillow core dependency; see "Decoding (bitmap 2026-12-16)" above).
   `--captcha` / `--captcha-out` / `--captcha-dir` + prompt remain the
   non-fatal human fallback; without Pillow decoding is skipped straight to
   the saved-PNG prompt.

Free-editor Save/Run **live-verified 2026-12-14** (ProgramID 7866:
custom test passed via CLI and in browser; approved real run passed
same day — 7866 left the list). Two extra rules found the hard way:

7. **Fire the snapshot poll (`snappoll`) before Save/Run** on free
   editors: the server evaluates the stored snapshot, not the posted
   `txtCode` (without it, Run returns an empty progresspanel forever).
8. Growl messages (e.g. Save’s “Code Saved Successfully!!”) live in the
   srmsg widget-config JSON inside `<script>` — extract `summary:` raw
   from the partial update, not via tag-stripped text.

**Tutor solving live-verified 2026-12-14** (Level 1, ProgramIDs 1626
char, 1627 float, 1628 double — declaration snippets, all passed
first-try; 1629 Scanner int + 1630 Scanner double needed **full
programs** (snippet alone fails compile with “unnamed classes” —
snippet-vs-full varies per lesson, compiler output shows which);
chapter advanced to 1631):
gate → captcha → tutor editor → real run passed. Two tutor-specific
rules: (9) post editor actions to the editor
form's own `action` (`tutorprogram.xhtml`, not `codeprogram.xhtml` —
wrong URL view-expires every post after entry); (10) do **not** fire
the snapshot poll on tutor editors (it view-expires there; browser
Save/Run work without it, unlike CODETRACK free editors).
Offline tests: `tests/test_solver_*.py` (87-test suite total).

**Submission is a textarea replacement, so match the editor's contract.**
`run_solution` posts `txtCode=<code>`, which *replaces* what the editor
already held. The same payload can therefore pass or fail depending on the
contract (`answer-format` C1–C6, recorded per program in the solutions repo's
`docs/ANSWER-FORMATS.md`): an empty editor takes a whole program; a
`// Your code below` marker needs the payload inserted at the marker; a
function skeleton with `{ }` takes the body (or the whole function, which
restates the signature); a pre-filled/boilerplate program needs a whole
program. A bare body dropped over a pre-filled program compiles to nothing.
`user_scripts/easy_formats.py` implements that decision (classify →
compose → refuse) for the batch solver; the CLI's `problems solve --code`
still posts verbatim, so pass a payload that matches the printed
`initial_code` from `problems editor`.

**Watch mirrors must resolve the problem button before a solving run.**
`solved` problems leave the list immediately, so resolving the button id
after a passing run raises `ProblemsError` — the old post-run mirror
swallowed that and the browser never navigated past login. Mirrors now
resolve up front, navigate in the browser's own session (before the run),
warn on stderr instead of failing silently, and display the submitted
code/blanks in the mirror editor afterwards (`site.mirror(...,
final_button_id=...)`, `site.show_submitted`).

**Harvest helpers (for solution-writing assignments):**
`problems units --category C --track T --set CH` prints every unit's
solution code for a *completed* Level 1 chapter (summary selector walk);
`problems editor …` opens an editor read-only and prints
kind/languages/initial_code/blanks (saves/runs nothing). The same read is
available in the library as `site.solution(...)` / `solver.view_solution(...)`
(`dict[language, code]`, `{}` when none rendered), and interactive solve
offers a "View solution first?" step after opening the editor. ⚠️
`problems solution` must NEVER be used on unsolved problems (site
solutions may cost points; waived only on test accounts) — solved-inspected
answers come only from completed summary pages via `problems units`.

## Evidence / traces

- Playwright session: `-s=skillrack` (headed, persistent profile).
- This doc + `docs/01-login.md` are the curated proof. Raw snapshots/logs under `.playwright-cli/` (git-ignored).
- Captcha helper: `scripts/solve_captcha.py`; corpus scorecard: `scripts/benchmark_captcha.py`.
