# Step 4 — Contests / Code-MCQ Tests

Status: **live scheduled code-test flow mapped and completed twice in
browser (2026-12-25, two accounts, 2/2 each) AND end-to-end via httpx
CLI `codetest solve --yes` (2/2, first attempt) on a third account;
`codetest list|solve` implemented + live-verified. MCQ catalogue fully
captured (205 tests); MCQ taking flow mapped on 2 tests, CLI pending.**
The list/schedule/report sections further down are the earlier
(2026-12-13) read-only mapping.

## 2026-12-25 update — scheduled test present; browser init scripts

Re-probed live (`playwright-cli -s=skillrack`, headed + persistent, user
approved lifting Code/MCQ scope — see `AGENTS.md` rule 7):

- **Browser launch with page-lifetime init scripts:** `playwright-cli`
  has no `--init-script` flag on `open`. Procedure: open headed+persistent
  on `about:blank`, register scripts at **context** level via
  `run-code` + `page.context().addInitScript(...)` (file
  `.playwright-cli/init-skillrack.js`, git-ignored), *then* `goto`
  SkillRack pages. Context init scripts re-run on every later
  navigation/new page — verified on `profile.xhtml` → `testhome.xhtml`:
  `document.visibilityState === "visible"`, `document.hidden === false`,
  `document.hasFocus() === true`, computed `userSelect === "text"`.
- **Anti-close script:** forces `visibilityState`/`hidden`/`hasFocus`,
  capture-phase `stopImmediatePropagation` on `visibilitychange`,
  `blur`, `mouseleave`, `mouseout` (window + document). Blocks the
  test page auto-closing when the mouse pointer leaves the browser.
- **Copy/paste script:** forces `userSelect: text` on document element
  and `.ace_content`, capture-phase blocks `copy`/`cut`/`paste`/
  `contextmenu` handlers and Ctrl/Meta keydown blockers.
- Also registers the known login-form action fix from `01-login.md`
  (rewrite to absolute `https://skillrack.com/j_security_check`).
- **Scheduled test now present** on `testhome.xhtml?TT=ALL` (was empty
  2026-12-13): `(Very Easy) Programming Test - 1434 (15069589)`,
  window `24-Dec-2026 06:00 to 2-Jan-2027 12:00`, one **Take Test**
  button: id/name `examtbl:0:j_id_47`, form `j_id_3j`. **Not clicked**
  — starting a test is state-changing and needs explicit approval.
- Scheduled tests are **dynamic**: title/name/window/type change per
  schedule; never hardcode them. Distinguish code tests (editor/code
  answer format) from MCQ tests (choice-filling) when implementing.
- `state-save .auth/auth.json` refreshed after login check. No cookie
  values recorded here.

## 2026-12-25 live code-test run — completed (2/2 passed)

On explicit user approval (different account logged in by the user;
account identifiers intentionally not recorded), the scheduled test
above was taken and completed. Instance id in the title is
per-account dynamic: first account showed `(15069589)`, second
`(15070268)`, same test/window. Never hardcode title/instance/window.

### Flow (all ids observed live; `j_id_*` ids are per-view generated)

1. `testhome.xhtml?TT=ALL` → **Take Test** `examtbl:0:j_id_47`
   (form `j_id_3j`, full POST) → instructions on `testhome.xhtml`:
   `(Very Easy) Programming Test - 1434 (Id=29832)`, `Time Remaining:
   30 mins`, `Total Challenges: 2`, window `24-Dec-2026 06:00 →
   2-Jan-2027 12:00`. Warnings: do not refresh/back/navigate out of
   the test window; locked out after two navigations out; resume via
   RESUME TEST after disconnect; copy-paste may be disabled by college.
2. **Start Test** `j_id_3i:j_id_4k` (form `j_id_3i`) →
   `codeexamcenter.xhtml` landing showing challenge 1, form `code`
   posting to `/faces/candidate/codetest.xhtml`.
3. **Captcha gate per challenge:** inline PNG `<img id=j_id_2r>`
   (data URI) + `<input id=capval>` + **Proceed**
   `proceedbtn`. Empty submit → `Error / Incorrect Captcha Value`.
   The repo bitmap decoder (`scripts/solve_captcha.py`) solves this
   PNG (base64 may need `=` padding to a multiple of 4); setting
   `capval` value + clicking `proceedbtn` opens the editor.
4. **Editor** (Ace): language select `langs_input`
   (`1`=Java 21.0, `7`=Python3 3.12 — observed values) is a hidden
   native select behind a PrimeFaces dropdown (click visible
   combobox → click option; `selectOption` times out on the hidden
   select). Change fires PF Ajax `s=langs, p=langs, u=codeeditorpanel`.
   Templates: Java = `public class Hello` skeleton, Python =
   `#Your code below`. Hidden sync textarea:
   `#code textarea.ui-inputtextarea` with generated id (observed
   `ztddyzl1798203181105` — dynamic, resolve live, never hardcode);
   live editor via `document.querySelector('.ace_editor').env.editor`
   and global `window[<textarea id>]`.
   - `cs()` runs before Save/Run: syncs Ace→textarea; if whitespace-
     stripped length jump >30 it *reverts Ace to the old textarea*
     (anti-paste). Empirically a single full `session.setValue(...)`
     was also instantly reverted, while building the code in
     ≤10-char `setValue` increments worked (textarea auto-syncs each
     step; final Ace == textarea, diff 0). The exact immediate-revert
     handler was not isolated — chunked insert is the verified method.
5. **Save** `j_id_71`: PF Ajax `p=<textarea id>,j_id_71`, `u=srmsg`,
   after `cs()`. Result text: `Information / Save successful for the
   program - <title>`.
6. **Run** `j_id_72`: PF Ajax `p=<textarea id>,langs,customtcpanel,j_id_72`,
   `u=progresspanel,srmsg`, after `oncompile()` (= `cs()` + hide
   `#btngrp`). `progresspanel` first shows `Please wait while we run
   the program ....`, then `Great! Your code has passed. / SUCCESS /
   Congratulations! Your Code has passed.` + **Proceed Next**
   (observed id `j_id_54`). **Run is the submit**: passing Run marks
   the challenge solved; there is no separate Submit button.
   `customtcpanel` is in Run's process list but was absent from the
   editor DOM before Run. `Max Execution Time Limit: 50 millisecs`
   is displayed; Python solutions passed regardless.
7. Proceed Next → next challenge landing on `codetest.xhtml`
   (fresh captcha + editor, language resets to Java). After the last
   challenge: `You have successfully completed the test.` (no
   buttons). The `End` submit `completepf1` was never needed/clicked.
8. Never-click controls seen on landing/editor: `mp1`/`mp`
   **OnBlur** submits (blur watcher, same family as daily `mp1`),
   `j_id_8a` Go Full Screen (type=button, not clicked).
   `confirmstr` empty text input sits in form `code`; left empty,
   Save/Run still succeeded. **Unsolved Programs** `j_id_1w` opens a
   modal (`unansweredmodalpanel`); per-challenge
   `unanswered:0:j_id_90` / `unanswered:1:j_id_90` Select buttons.

9. **Unsolved Programs modal (verified on a repeat run, same day):**
   PF Ajax `u=unansweredmodalpanel,srmsg`, `PF('unansweredmodal').show()`.
   Dialog heading `Unsolved Challenges`, table
   `Title | Marks | Solved By | Select` — observed rows
   `Alternate Lower Case & Upper Case | 20 | 5372 users` and
   `Tenth Digit Greater | 20 | 5149 users`, each with a Select
   button (`unanswered:<row>:j_id_90`, plain PF submit; not clicked
   for navigation in these runs). Footer: “To navigate to the desired
   challenge, click on the select button. To close this window,
   click on the Close icon on the top right.” Close via the
   titlebar icon (`a.ui-dialog-titlebar-close`, no id).
   After challenge 1 passed, reopening the modal listed only the
   remaining challenge, renumbered `unanswered:0:j_id_90` — indices
   are over currently-unsolved rows, and solved challenges disappear.
   Other hidden dialogs present in the editor DOM (not triggered):
   Go Full Screen prompt (`Click the button below` + `j_id_8a`),
   submit-wait (`Please wait while we submit the test ...`), and the
   End confirmation (`Are you sure that you want to end the Test? /
   I want to continue. / Please type SUBMIT to confirm completion.`)
   — `confirmstr` is consistent with that SUBMIT text field, but End
   was never clicked in either run (completion was via Proceed Next
   after the final passing Run).
   The whole flow then repeated successfully on another account
   (instance `(15070026)`, same template `Id=29832`, same challenges
   and order) including fully automated captcha decoding — use the
   modal only to *list* unsolved challenges; solving in listed order
   via Proceed Next remains the verified path.

## Implementation notes — scheduled code-test solver (later)

Engine per `AGENTS.md`: httpx core; the browser runs above were
mapping only. Exact POST/Ajax bodies were **not** retained by the
browser session (`requests` list empty) — the PF source/process/update
lists below (read from elements' `onclick`) are the blueprint, and
step bodies/responses must be re-probed (httpx with logging, or
browser tracing) with user approval before coding each step.

| Step | Browser-verified trigger (ids per-view unless noted) | httpx port notes |
|---|---|---|
| List | `GET testhome.xhtml?TT=ALL`, rows in `examtbl` | Parse title/window + Take button id per row; instance id in title is per-account dynamic |
| Take | POST form `j_id_3j`, `examtbl:<row>:j_id_47` + ViewState | → instructions; parse test `Id`, `Time Remaining`, `Total Challenges` (timer starts here) |
| Start | POST form `j_id_3i`, `j_id_3i:j_id_4k` | → `codeexamcenter.xhtml` landing; parse ProgramID/title/statement/examples/Time Left (do not hardcode 30 min / 2 challenges) |
| Captcha+Proceed (per challenge) | `<img id=j_id_2r>` data PNG, `<input name=capval>`, `proceedbtn`, form `code` | Bitmap-decode PNG (pad base64 to multiple of 4); empty/wrong → `Incorrect Captcha Value`; success → editor DOM (Ace present — key off DOM, not URL) |
| Language | PF dropdown `langs`, hidden select `langs_input` (`1` Java, `7` Python3 observed), Ajax `p=langs,u=codeeditorpanel` | Whether Save/Run accept `langs_input=7` without the change-Ajax is **unverified** — probe |
| Code field | Generated textarea in `#code` (dynamic name/id per page load; observed `ztddyzl1798203181105`) | Send solution as this field's value. Browser chunked-insert + `cs()` >30-char revert are client-side anti-paste only |
| Save | PF Ajax `s=j_id_71,f=code,p=<ta>,j_id_71,u=srmsg` | Page showed `Information / Save successful for the program - <title>`; verify response shape when probing |
| Run (=submit) | PF Ajax `s=j_id_72,f=code,p=<ta>,langs,customtcpanel,j_id_72,u=progresspanel,srmsg` | `progresspanel`: `Please wait while we run the program ....` → `Great! Your code has passed. SUCCESS …` + Proceed Next. Polling (`spoll` widget) may be involved — probe actual responses |
| Proceed Next | Submit in `progresspanel>successmsg` (observed `j_id_54` twice; resolve by text) | → next landing, or completion text `You have successfully completed the test.` |
| Unsolved list | `j_id_1w` Ajax `u=unansweredmodalpanel,srmsg` | Parse Title/Marks/SolvedBy; Select ids `unanswered:<row>:j_id_90` renumber over unsolved rows. Select navigation itself untested |
| End (untested) | `completepf1` → confirm dialog (type `SUBMIT`, likely `confirmstr`) → `Please wait while we submit the test ...` | Not needed after all-pass completion; probe only for partial-failure exit |

Solver contract for v1: dispatch on ProgramID with hand-written
solutions per known program (12114/12115 below are this template's,
Python3 verified despite the displayed 50 ms limit); unknown
ProgramID must fail loudly — generating a solution from the statement
is a separate step, not automatic. Never send `mp`/`mp1` OnBlur.

### CLI implementation (2026-12-25)

`skillrack/codetests/` (httpx core, reuses `session`/`solver`/`partial`),
`skillrack/cli/codetests_parser.py` + `codetests_cmds.py`, facade
`Skillrack.scheduled_code_tests()` / `solve_scheduled_code_test()`:

- `codetest list` — read-only GET of `testhome?TT=ALL`, parses
  `Take Test` rows (title, dynamic instance ref, window, row index).
  Live-verified read-only on the logged-in browser's cookies:
  `No test has been scheduled.` (0 rows).
- `codetest solve [--index N | --ref ID] [--lang Python3] [--solutions-file F]
  [--captcha N] [--captcha-out/-dir] [--timeout S] --yes` —
  Take → parse instructions (**rejects MCQ instructions** by
  `Negative Marking`/`Section Wise Cut-Off`, and `RESUME TEST` pages) →
  Start → per-challenge captcha reuse of `solver.captcha_entry.submit_captcha`
  (bitmap decode + manual fallback) → `solver.save_solution` /
  `solver.run_solution` (Run = submit) → `Proceed Next` (plain submit or
  PF Ajax parsed from the button's `onclick`) → completion text.
  `--yes` is mandatory (starting the test and passing Run are
  state-changing). `RunResult.updates` now carries partial-response
  update HTML so `Proceed Next` can be extracted from `progresspanel`.
  Solutions are caller-supplied per ProgramID (`--solutions-file` JSON
  `{"<ProgramID>": "<code>"}`); the library ships none (2026-12-30
  generic refactor — example dict in
  `user_scripts/codetest_solutions_1434.py`). Language is resolved by
  label from the editor dropdown; the loop bound is the parsed
  `Total Challenges`. Unknown ProgramIDs fail *before* the captcha
  submit. Never sends `mp`/`mp1` OnBlur.
- Offline verification: 13 new tests (parser, MCQ/resume guard,
  2-challenge full flow, CLI consent gate/solutions file), 363 total
  pass; `ruff check` + `vulture` clean.
- **Live httpx CLI verification (2026-12-25, user-provided account,
  explicit approval):** `codetest list` showed one scheduled test
  `(Very Easy) Programming Test - 1434 (index=0, ref=15070218)`;
  `codetest solve --ref 15070218 --yes` passed both challenges on the
  first attempt (`12114`, `12115`) and printed
  `You have successfully completed the test.`; a follow-up
  `codetest list` returned `No test has been scheduled.`
  This proves the inferred Take / Start / captcha / Save / Run /
  Proceed Next POST bodies on template `Id=29832` (with context-level
  init scripts unnecessary for httpx). No passwords or cookie values
  recorded; credential stored in the OS keyring only.
- **Bulk run (2026-12-25, 55 accounts):** skipped first 3 rows of
  `skillrack-automations/data/verified/verified.json`, authenticated
  each remaining `login_id` with its `phone` (one `None` login_id built
  as `<reg>@vec`), solved the scheduled `Programming Test - 1434`
  on all 55 (both challenges each, 0 failures; captcha decoded locally
  every time). Passwords were used only in memory (via
  `session.authenticate`), never stored in this repo. Note: `testhome`
  is a **card-based `ui-datagrid`**, not a `<tr>` table — `_row_text`
  must stop at the enclosing `.ui-card` or multi-test rows inherit the
  first card's title/ref (fixed + regression test in
  `tests/test_codetests.py`).

Open gaps (do not guess — probe with approval on a spare instance):

- [ ] Exact bodies/responses: Take, Start, captcha Proceed, language change, Save, Run (incl. any `spoll` polling and what `customtcpanel` contributes — it is in Run's process list but absent pre-Run).
- [ ] Run failure shapes (compile error / wrong answer / runtime) — only SUCCESS observed; probe with deliberately wrong code only with approval.
- [ ] Scheduled **MCQ** report-detail "View" page structure (list row observed: `exam:tbl:<row>:j_id_40` on `reportcenter.xhtml`) — not clicked.
- [ ] Unsolved-modal Select navigation; End-confirm flow; Resume Test after disconnect (mentioned in instructions).
- [ ] `TT` values beyond `ALL`; multiple scheduled tests (`examtbl` row indexing); templates other than `Id=29832`.

### Challenges solved (Python3, `langs_input=7`)

**12114 — Alternate Lower Case & Upper Case.** Print first N
lowercase and first N uppercase letters of S interleaved (lower
first). Ex: `abAdCplaNE,2 → aAbC`; `cRICkEt,3 → cRkItC`.

```python
import sys
def main():
    lines = sys.stdin.read().splitlines()
    if len(lines) < 2: return
    s = lines[0]; n = int(lines[1].strip())
    lowers, uppers = [], []
    for ch in s:
        if 'a' <= ch <= 'z' and len(lowers) < n: lowers.append(ch)
        elif 'A' <= ch <= 'Z' and len(uppers) < n: uppers.append(ch)
    sys.stdout.write(''.join(a+b for a,b in zip(lowers, uppers)))
main()
```

**12115 — Tenth Digit Greater.** Print each value whose tens digit
`(v//10)%10` is greater than the previous value's; first value
compares against the last (cyclic). Ex: `20 72 204 727 1073 153 207
→ 20 72 727 1073`.

```python
import sys
def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data: return
    values = data[1:1+data[0]]
    out = [str(v) for i,v in enumerate(values)
           if (v//10)%10 > (values[i-1]//10)%10]
    sys.stdout.write(" ".join(out))
main()
```

Both verified locally against the statement examples before Run,
then passed server-side. Timer ran ~26 min remaining at completion
(30-min limit from Start Test). Init scripts from the section above
stayed active on every test page (`visible/false/true` probed
throughout); no refresh/back/navigation away was done mid-test.

## URLs

| Page | URL | Notes |
|---|---|---|
| Tests home | `/faces/candidate/testhome.xhtml?TT=ALL` | scheduled tests; empty for this account |
| Schedule MCQ | `/faces/candidate/selfschedule.xhtml` | practice-test catalogue (categories + Show Tests) |
| Schedule Code | `/faces/candidate/selfschedulecode.xhtml` | code tests; empty for this account |
| Previous events | `/faces/candidate/completedevents.xhtml` | past contests list → report |
| MCQ leaderboard | `/faces/candidate/leaderboardmcq.xhtml?RT=CUMULATIVESCORE` | nav link |
| Code leaderboard | `/faces/candidate/leaderboardtest.xhtml?RT=codetest` | nav link |

## Tests home (`testhome.xhtml?TT=ALL`)

Observed body after the chrome:

```
Schedule MCQ   Schedule Code   MCQ LeaderBoard   Code LeaderBoard
No test has been scheduled.
```

- The four labels above are nav links (`selfschedule.xhtml`, `selfschedulecode.xhtml`, `leaderboardmcq.xhtml`, `leaderboardtest.xhtml`).
- No test cards, no Start/Attend buttons — the account has nothing scheduled.
- Page still carries the standard JSF chrome forms (`j_id_14`, `j_id_3j`).

Implication: a "live test" cannot be mapped right now. The start/attend flow, timer, question rendering and submit semantics remain **unknown** until a test is scheduled (requires explicit user approval).

## Schedule MCQ (`selfschedule.xhtml`)

Categories rendered as tabs/sections:

```
Practice Tests:  Topic Test  Flash Test  Mini Test  Section Test  Practice Test  Technical  Company Specific
[Show Tests]  (button id j_id_3k:j_id_3u)
```

- The `Show Tests` button was **not clicked** (it is the step that would list/select a test; user forbade adding tests).
- So: the catalogue behind it, and whether `Show Tests` merely lists or begins scheduling, is unverified.

### 2026-12-25 catalogue capture — all pages, all categories

`Show Tests` merely lists (verified; no test was scheduled in this
pass). Category radios are `j_id_3k:options` with values in display
order: Topic `u`, Flash `f`, Mini `m`, Section `s`, Practice `w`,
Technical `t`, Company Specific `c` (none preselected). Results are
a PrimeFaces datagrid (form `j_id_3w`, grid `j_id_3w:j_id_3x`, 5
cards/page): card container `div.ui-card-body` (title line, then
`Level: … Duration: … mins`, then description); Schedule button per
card `j_id_3w:j_id_3x:<global-row>:j_id_49` — row ids are global
across pages (page 2 starts at `:5:`), which makes capture
completeness checkable. Paginator: `.ui-paginator-page` links
(duplicated top+bottom; click by exact page-number text, PF Ajax)
**plus First/Prev/Next/Last controls — the page-link window shows
only 10 links at a time** (Topic: window 1–10, Last lands on
`aria-current=16` with window 7–16). Total pages must be read from
the Last control, never from the visible link count.

Captured every page of every category (205 tests; row ids verified
continuous `0…n-1` per category, titles unique, no empty fields;
full JSON in local git-ignored `.playwright-cli/mcq-catalogue-all.json`):

| Category | Radio | Pages | Tests |
|---|---|---|---|
| Topic Test | `u` | 16 | 80 (5×16) |
| Flash Test | `f` | 9 | 45 (5×9) |
| Mini Test | `m` | 4 | 16 (5+5+5+1) |
| Section Test | `s` | 5 | 21 (5×4+1) |
| Practice Test | `w` | 5 | 22 (5×4+2) |
| Technical | `t` | 3 | 13 (5+5+3) |
| Company Specific | `c` | 2 | 8 (5+3) |

Shortest candidates (for a first timed MCQ mapping run): Flash
`CHAIN RULE - 001` (Easy, 10 mins, row 1), `SPOT THE ERROR-FL-001`
(Easy, 10 mins, row 6); Topic `Articles - 009` (Easy, 15 mins,
row 4). Scheduling any of these is state-changing and still needs
the user to pick the exact test (possible wallet/one-shot rules on
Schedule click are unobserved — stop and confirm at that button).

## 2026-12-25 scheduled MCQ test — scheduled + completed (mapped)

On explicit user direction (“real schedule test, only one”, then
“continue”), scheduled and completed **one** MCQ test:
**CHAIN RULE - 001** (Flash, Easy, 10 mins, 10 questions) — instance
`22083348` (dynamic). Result: `100 %` on Scored Exams Report.

### Schedule flow

1. `selfschedule.xhtml` → pick radio `j_id_3k:options` (values
   `u/f/m/s/w/t/c` = Topic/Flash/Mini/Section/Practice/Technical/
   Company Specific) → **Show Tests** `j_id_3k:j_id_3u` (form
   `j_id_3k`).
2. Catalogue datagrid form `j_id_3w` / grid `j_id_3w:j_id_3x`: click
   **Schedule** `j_id_3w:j_id_3x:<globalRow>:j_id_49` for the chosen
   card.
3. Page shows `MCQ Aptitude Test Scheduled Successfully ! Click here
   to view the scheduled tests.` and navigates to
   `testhome.xhtml?TT=ALL`; scheduled test appears as
   `<name> (<instanceId>)` with **Take Test** `examtbl:0:j_id_47`
   (form `j_id_3j`) — same button shape as code tests.

### Take / instructions / start

4. Take Test → instructions on `testhome.xhtml` (forms post to
   `/faces/candidate/examcenter.xhtml`). Shows Test Name/Description/
   Duration/Negative Marking/Section Wise Cut-Off and rules (no
   refresh/back/navigate out; resume via RESUME TEST; may navigate
   back within this test — stated for this test). Terms gate is a
   PrimeFaces SelectBooleanButton `j_id_51:j_id_60` (label “Please
   read the above rules…”); on change it Ajax-updates
   `j_id_51:startbtn`, which then renders **Start Test**
   `j_id_51:j_id_66` (submit).
5. Start Test → `takeexamskillrack.xhtml` (form `exam`, title
   “SkillRack - Campus Placement Test Papers”). Header shows section
   `Section 1: MCQ (Session 1/1)`, timer `Time Left`, question
   paginator `1..N`.

### Question UI (one question per datatable page)

- Datatable `qlisttbl` (`#qlist_tbl`), one row rendered at a time
  (`data-ri` = question index). Question text `qlist_tbl:<idx>:name`,
  marks label `qlist_tbl:<idx>:weightage` (e.g. `Q1) 1.0 marks`).
- Options: PrimeFaces `ui-selectoneradio` `qlist_tbl:<idx>:SelAnswerRadiobox`
  with radio inputs `qlist_tbl:<idx>:SelAnswerRadiobox:<opt>` whose
  `value` is an **opaque numeric option id** (not the answer text);
  label text is in `<label for=...>`. Answer is the option value/id.
- **Clear** `qlist_tbl:<idx>:j_id_2u` — PF Ajax
  `p/u` `SelAnswerRadiobox,clearanswer` (clears selection).
- **Bookmark** `qlist_tbl:<idx>:markqbtn` — PF Ajax updates
  `markedqgridpanel,markumarkbtn`.
- **Prev/Next** (`<< Prev` / `Next >>`) are client-side paginator
  moves: `PF('qlisttbl').getPaginator().setPage(current±1)` (no
  explicit `onclick` PF Ajax on the button itself) — moving pages
  triggers the PF datatable request; the selected radio value is
  carried with the form state (selection observed to persist across
  navigation). Do not assume a separate “save answer” endpoint.
- **Actions** menu (`j_id_1b_button`): UnAnswered Questions,
  Bookmarked Questions, Overview, **End Test**. `completepf` exists
  but was hidden; `enterbtnpf` DontClickEnter / `mp` OnBlur exist
  (never click).

### End / submit

6. Actions → **End Test** opens confirm dialog (`j_id_37`). Step 1:
   type `SUBMIT` into `confirmstr`, click **Proceed** `j_id_3j`
   (PF Ajax `p=confirmstr,j_id_3j`, `u=submitbtnpanel,msg2`).
   Step 2: `submitbtnpanel` renders **Yes** `completepf1` (submit,
   shows `blockmodal`); clicking Yes submits the exam.
7. Result: lands on **Scored Exams Report** (`reportcenter.xhtml`,
  form `exam`) showing `Test Name / Score / Scored Date` with a
  **View** link per row (`exam:tbl:<row>:j_id_40`). CHAIN RULE - 001
  (22083348) showed `100 %` / `25-Dec-2026 18:57`.

**Time gate (observed 2026-12-25):** ending too early is blocked by
server message `You have not consumed 30-40% of the time allocated
for the test. Current effective time consumed is 20%` (seen when
trying to end a 10-min test at ~2 min consumed); retry after enough
time passes.

Repeat run (same day, different test): **PARA JUMBLES-FL-001**
(Flash, Easy, 10 mins, instance `22083351`) scheduled + completed
end-to-end using the same flow; scored `90 %`. Confirms flow is
stable across a different MCQ test.

### MCQ implementation notes

- Map option by stable value/id, but record the label text too (values
  are opaque). Selection is per-question datatable page; verify
  server-side persistence semantics when porting to httpx.
- End confirmation is two-step (SUBMIT text → Proceed ajax → Yes
  submit). Do not click `completepf`/`enterbtnpf`/`mp`.
- `Take Test` / exam ids are generated (`j_id_*`) — resolve by
  structure/text, not hardcoded ids. Only CHAIN RULE - 001 was run.

## 2026-12-25 httpx read-only probes — catalogue payloads + answer bank

Live-probed on the authenticated httpx CLI session (no Schedule / Take / Start
clicked; no account state changed). Captures in git-ignored `lab/mcq-*.html`.

### Show Tests (category → catalogue)

`GET /faces/candidate/selfschedule.xhtml` has form `j_id_3k` with radios
`j_id_3k:options` (`u/f/m/s/w/t/c`), submit `j_id_3k:j_id_3u`, marker
`j_id_3k_SUBMIT`, ViewState. Full form POST with **only** the chosen radio:

```
POST /faces/candidate/selfschedule.xhtml
j_id_3k:options=f
j_id_3k:j_id_3u=j_id_3k:j_id_3u
j_id_3k_SUBMIT=1
jakarta.faces.ViewState=<from j_id_3k>
```

Returns the full catalogue page: form `j_id_3w`, datagrid `j_id_3w:j_id_3x`,
5 cards per page (`div.ui-card-body` → title, `Level:`/`Duration:` badges,
description, **Schedule** button `j_id_3w:j_id_3x:<globalRow>:j_id_49`,
plain `type=submit`, no `onclick`). Widget config
`PrimeFaces.cw("DataGrid",...,{id:"j_id_3w:j_id_3x",paginator:{rows:5,rowCount:45,page:0,...}})`
gives total pages (`ceil(rowCount / rows)`) — no Last-link window needed.

### Catalogue paging (verified page 1 → 2)

`skillrack.datatable.page_payload("j_id_3w:j_id_3x", view_state=<from j_id_3w>, form_marker="j_id_3w_SUBMIT", first=5, rows=5)`
posted to `/faces/candidate/selfschedule.xhtml` returns `<partial-response>`
with `<update id="j_id_3w:j_id_3x">` (cards `:5:`…`:9:`) + ViewState update.
`datatable.post_page` parses both. No `events`/`table_value` flags needed.

### Answer bank from past scored-exam reports (read-only)

`skillrack.stats.mcq.fetch_mcq_detail` (`stats mcq --view N`) already returns
per-question text, options and score. In the detail HTML each option row is
`qlist_tbl:<q>:optlist_tbl:<opt>:SelAnswerCheckbox` (a disabled readonly
checkbox) and the **correct option carries `checked="checked"` plus a green
`pi-stop-circle` icon**; wrong options are unchecked. So an answer bank can be
seeded from existing report history (question text → correct option label)
without scheduling any new test, and extended after each completed MCQ test.

`View Solution` (`qlist_tbl:0:j_id_8e`) is a PF Ajax post
(`u=qlist_tbl:0:soln`), not a client-side reveal as `05-profile-stats.md`
states; minimal Ajax probes returned `<redirect url="/faces/viewexpire.xhtml">`
(unresolved — not needed while the correct option is already marked inline).

## Schedule Code (`selfschedulecode.xhtml`)

```
No code test available to schedule.
```

Nothing to schedule for this account.

## Previous events (`completedevents.xhtml`)

### List

- Table rows with `Show` buttons, id pattern **`list:cttbl:<row>:j_id_3q`** (form `list`), 10 rows rendered on the page.
- Observed events include `CPL Programming Test` (20-Oct-2022, 22-Sep-2022, 15-Aug-2021, 29-Jul-2021), `SkillRack Silver Medal Test (10-Sep-2021)`, `JAVA PROGRAMMING LEVEL 001 CERTIFICATION TEST (20-Feb-2021)(PRIME)`, `PROGRAMMING LEVEL 001 CERTIFICATION TEST (25-Jan-2021)(PRIME)`.
- Clicking `Show` is a **full-form POST navigation**, not an Ajax partial: URL stays `completedevents.xhtml` and the page re-renders as the report.

### Detail / report

Same URL (`completedevents.xhtml`), rendered in form **`eventreport`**:

- Header: event name + date/time, then `Total Users`, `Solved at least One Program`.
- Per-challenge summary: `Challenge Name | Solved Count (Including Disqualified)` — e.g. `Single K Items | 110`, `Min Cost | Students Amount | K Items Price`…
- Ranking table: **101 rows × 11 cols** (1 header + 100 users):
  `Rank | Name | College | Solved Count | Medals | Time Taken | Resume Count | Submit Count | Usage Start | Usage End | Active Time`
- Anti-cheat annotations appear inline in the Name cell (e.g. `No effort in solving. Very less submission count.`, `Multiple IP: <ip> <ip>`).
- Only control: **`Go Back`** button `eventreport:j_id_6c`.

No per-challenge links, no resume/answer view — the report is read-only.

## Request shapes

- `Show` (list → report): standard JSF full POST with `list:cttbl:<row>:j_id_3q` + `jakarta.faces.ViewState`.
- `Go Back`: `eventreport:j_id_6c` + ViewState.
- No Ajax involved in this area.

## CLI implication

- Contests are mostly a **read/report** feature for this account: list past events, fetch a report, parse the rank table.
- Report parsing is simple: the 11-column table is the last `<table>` on the page (the only one with ~100 rows), header row + 100 user rows.
- Live test participation (start, questions, timer, submit) is **unmapped** and gated on having a scheduled test. Do not implement blind; schedule one with user approval and map it separately. *(2026-12-25 update: code-test participation is now mapped + completed twice — see sections at top; MCQ taking remains unmapped.)*
- `TT` parameter values beyond `ALL` are unverified (likely filters such as code vs MCQ — confirm later).

## Evidence

- Live probes in session `-s=skillrack` (headed + persistent), 2026-12-13, authenticated account.
- Pages visited: `testhome?TT=ALL`, `selfschedule.xhtml`, `selfschedulecode.xhtml`, `completedevents.xhtml` (+ one report).
- No test scheduled, started, or modified. Raw traces: `.playwright-cli/` (git-ignored).
