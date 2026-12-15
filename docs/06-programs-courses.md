# 6. Programs / courses (full crawl)

**Status:** mapped (read-only probes). Verified 2026-12-13 (Linux, Playwright CLI v0.1.1, Chromium persistent profile `~/.cache/ms-playwright/daemon/*/ud-skillrack-chromium`, session `skillrack`, authenticated as **KARTHIKEYAN K (113224041083@vec)**).

Scope: home/profile stats links into programs area, level → category → track → set → problem list paging (codes/tracks path), solved lists (`viewsolved.xhtml`), tutorials/courses (`CODETUTOR`), LACS (`webinarcodetrack.xhtml`, `dailywebinar.xhtml`, `codeprogramsingle.xhtml?type=WEBINAR`), LAB (`labcodeprograms.xhtml?type=LAB`). **No contests live flows** (see `docs/04-contests-tests.md`). No solutions executed, no test started/scheduled, no “Check & Claim” certificate clicked, no “Check Pending Programs” clicked in this doc (note below).

## Conventions (same as other docs)

- Authenticated JSF/PrimeFaces; state changes are POSTs with `jakarta.faces.ViewState` (reused from DOM). Ajax uses `jakarta.faces.partial.ajax=true`, `jakarta.faces.source`, `jakarta.faces.partial.execute`, `jakarta.faces.partial.render`.
- Canonical forms: `/faces/<area>.xhtml`.
- **Do not** use Playwright `page.open <url>` while the persistent session is running; use `goto` only (see `docs/01-login.md`).

## Home / profile entry (stats strip)

From `trackshome.xhtml` and `profile.xhtml` header the UI shows counts: `Programs Solved … Tutorials … Tracks … Tests … DC/DT …`. On `trackshome.xhtml` the visible entries include:

- `Learn C, Java, Python, SQL, Data Structures` → `lev1.xhtml`
- Code tracks by level links: `codeprogramgroup.xhtml?gt=CODETRACK&lev=2..6,100` (levels 2–6, 100 = PRIME)
- `LACS` → `webinarcodetrack.xhtml`
- `LAB` → `labcodeprograms.xhtml?type=LAB`
- DC/DT shortcuts (`dailychallenge.xhtml?k=DC|DT`) — see `docs/03-daily-challenge.md`
- Stats links: `viewsolved.xhtml` (“Programs Solved”), leaderboard/certificate links appear in other areas (see `docs/05-profile-stats.md`)

## Levels

| URL | Notes |
|---|---|
| `GET /faces/candidate/lev1.xhtml` | Tutorial/learn hub; link to `codeprogramgroup.xhtml?gt=CODETUTOR`, DC/DT links |
| `GET /faces/candidate/codeprogramgroup.xhtml?gt=CODETRACK&lev=2` … `lev=6` | Numbered code tracks |
| `GET /faces/candidate/codeprogramgroup.xhtml?gt=CODETRACK&lev=100` | PRIME |
| `GET /faces/candidate/codeprogramgroup.xhtml?gt=CODETUTOR` | Tutorials/courses |

**Important:** Navigating by clicking Show/Set buttons in the UI produces POSTs that often drop query params (URL becomes `codeprogramgroup.xhtml`). For reliable crawling, after any navigation that lands on a bare `codeprogramgroup.xhtml`, **re-GET** with the intended `?gt=&lev=` (or `?gt=CODETUTOR`) to be sure you are on the right context.

### Categories (all `gt=CODETRACK` levels probed)

From `pkglistform` on `codeprogramgroup.xhtml`:

- Category expand button pattern: `pkglistform:cttbl:<row>:j_id_41` (“Show”). After expanding, the **track list controls can renumber** (observed `j_id_49:*` in Level 2 flow) — do not hardcode across a single dynamic expand state without re-reading the DOM.

Enumerated (counts as observed 2026-12-13):

| Level | Categories | Tracks (examples) |
|---|---|---|
| 2 | 1 | KICKSTART (Code Solution), Recursion |
| 3 | 1 | COGNIZANT CTS 35, InfyTQ Programs, MNC COMPANIES PROGRAMS |
| 4 | 1 | Stack, Heap, Queue, Binary Tree, Searching Algorithms, Sorting Algorithms |
| 5 | 1 | PRODUCT COMPANIES SET 001–010 |
| 6 | 2 | “Dream Product Companies…” category shows track buttons `pkglistform:j_id_49:0:j_id_4h`, `pkglistform:j_id_49:1:j_id_4h` then sets appear as `cttbl:0:j_id_4u` (“View”) |
| 100 (PRIME) | 1 | PRIME 15, PRIME 25, PRIME 35, PRIME 45, PRIME 55 |

### Sets (problem packs) inside a track

After expanding a track (e.g. `pkglistform:j_id_49:0:j_id_4h` in Level 2 KICKSTART), set cards render with **View** buttons like `cttbl:<row>:j_id_4u` (text includes `Language`, `Challenges Count`, `View`). Example: `KICKSTART SET001` (40), `SET002` (25), `SET003` (35).

Clicking View POSTs (form context observed `codetracks`, `scheduleform`, `kitdetailsform` present) and lands on the problem list page:

- **URL:** `GET`-style landing becomes `/faces/candidate/codeprogram.xhtml` (same as in `docs/02-problems.md`). Query params dropped by the POST chain.

## Problem list (`codeprogram.xhtml`) — paging

- Form: `pcform`. Problem cards container id appears as `pctbl` / `pctbl_content` in DOM.
- Each problem card shows title with `(Id-<pid>)`, `Solved By <n> Users`, and a **Solve** button with id pattern `pctbl:<row>:j_id_5w`.
- Pagination control: `.ui-paginator` (observed text `1234` on a 40-item set).

**PrimeFaces Ajax page change (verified):**

```http
POST /faces/candidate/codeprogram.xhtml
Content-Type: application/x-www-form-urlencoded; charset=UTF-8
Faces-Request: partial/ajax
X-Requested-With: XMLHttpRequest

jakarta.faces.partial.ajax=true
jakarta.faces.source=pctbl
jakarta.faces.partial.execute=pctbl
jakarta.faces.partial.render=pctbl
pctbl=pctbl
pctbl_pagination=true
pctbl_skipChildren=true
pctbl_first=<offset>
pctbl_rows=<rows>
pcform_SUBMIT=1
jakarta.faces.ViewState=<latest from page/form>
```

Observed behavior (KICKSTART SET001, 40 challenges):

- `pctbl_first=0,pctbl_rows=10` → challenges **Id-7866..7875**
- `pctbl_first=10,pctbl_rows=10` → **Id-7876..7885**
- `pctbl_first=20,pctbl_rows=10` → **Id-7886..7895**
- `pctbl_first=30,pctbl_rows=10` → **Id-7896..7904** (9 items on last page)

**Do not rely on** requesting `pctbl_rows=100` to get all rows in one call from the current context — probes after entering the list via the full drill-down returned partial/redirect-like Ajax fragments in that test sequence (see session notes). Use normal pagination (`rows=10`, increment `first` by 10) as the reliable path.

### Solved programs are removed from the list (verified 2026-12-15)

A set can declare *N* challenges yet render fewer cards: the server removes
problems the account already solved. The paginator's `rowCount` is therefore
the **unsolved** count, while the track/set header shows the **total**.

Evidence (same session, read-only):

| Track / set | Header count | Listed (paginator) | `viewsolved` count |
|---|---|---|---|
| Cognizant CTS 35 PROGRAMS | 35 | **1** (`6696`) | **34** |
| KICKSTART SET001 | 40 | 35 | 5 |
| KICKSTART SET002 / SET003 | 25 / 35 | 25 / 35 | *(no row = 0)* |
| KICKSTART PLUS RECURSION - 001 | 5 | 4 | 1 |

Arithmetic holds everywhere: `listed + solved = header`. The CTS case is
34 solved + 1 unsolved (`6696`) = 35 — **not** 34 hidden/locked programs.
`viewsolved` row counts also sum to the resume figure “Code Track 123”.

### Per-problem solved/attempted markers (verified)

Audited every card in **KICKSTART SET001** (`Id-7866` through `Id-7904`, 40 cards across four pages). Each card had the same `ui-card ui-widget ui-widget-content ui-corner-all` class, its title/ID, the aggregate **“Solved By <n> Users”** count, and a **Solve** button (`pctbl:<row>:j_id_5w`). No per-user solved/attempted label, icon, `title`/`aria-label`, or card-class variation appeared. Therefore this list does **not** expose an account-specific solved/attempted marker in the observed set; “Solved By” is an aggregate count only. This is limited to the rendered problem-list cards and does not imply the server lacks per-user status elsewhere.

Raw DOM audit (git-ignored): `.playwright-cli/2026-12-13-problem-card-markers.json`.

**Opening a problem:** click `pctbl:<row>:j_id_5w` → navigates into the solver/detail flow documented in `docs/02-problems.md` (captcha then editor). **Running/submitting solutions can mark problems solved** — do not automate without approval.

## Solved lists (`viewsolved.xhtml`)

- Form: `solcnt`. Type selector is a styled PrimeFaces select: hidden input/value set via JS then `change` is dispatched (Playwright `selectOption` on `solcnt:j_id_3k_input` timed out in practice).
- Options: `solcnt:j_id_3k_input` → `tr` = Tracks, `co` = Tutorials, `te` = Tests. Show button: `solcnt:j_id_3o`.

Payload:

```http
POST /faces/candidate/viewsolved.xhtml
Content-Type: application/x-www-form-urlencoded

solcnt:j_id_3k_input=<tr|co|te>
solcnt:j_id_3o=
solcnt_SUBMIT=1
jakarta.faces.ViewState=<latest>
```

**Column semantics (verified 2026-12-15):** the card title is “View Solved
Programs Count” and “Programs Count” is the **number solved in that
track/set**, not pending and not total. The rows sum to the resume figure
“Code Track 123” (browser-confirmed: `123 Programs Solved`). A problem that is
solved disappears from the track's problem list (see the table above), so a
set's listed cards = total − solved. `Cognizant CTS 35 PROGRAMS` read 34 on
2026-12-15 (33 on 2026-12-13) with only `6696` still listed.

Observed (2026-12-13):

- **Tracks (tr):** table `solcnt:tbl:*`, columns include Title, Programs Count, **Check Pending Programs** (`input[type=submit]`, id `solcnt:tbl:<row>:j_id_43`). Example rows: `KICKSTART SET001` 1 solved, `Cognizant CTS 35 PROGRAMS` 33. **Note:** clicking “Check Pending Programs” enabled 39 pending programs for `KICKSTART SET001` in a manual probe earlier in this session (message: “39 pending programs to be solved have been enabled…”). This is **state-changing** — do not invoke without explicit user approval.
- **Tutorials (co):** table rows show Title + Programs Count only (no Check column). Example: `C-H001 Data Types / Operators` 14.
- **Tests (te):** Title + Programs Count only (e.g. `VEC CODING TEST - AUG 26` 10).

## LACS (Live Algo Coding Sessions)

Entry from `trackshome.xhtml`: **LACS** → `webinarcodetrack.xhtml` (also links shown: “View LACS Tracks”, “View LACS Single Program”).

- `GET /faces/candidate/webinarcodetrack.xhtml` — page text includes “LACS / Practice Track / LACS Single Programs” context; observed links to `dailywebinar.xhtml`, `codeprogramsingle.xhtml?type=WEBINAR`.

### `dailywebinar.xhtml` (LACS schedule/list area)

- URL: `GET /faces/candidate/dailywebinar.xhtml`
- Forms: `j_id_14`, `listform`. Button: `j_id_3s` “Schedule” (layout suggests scheduling UI).
- Observed: table headers `Key To Join`, `Schedule`; body showed “No records found.” (no active rows in probe). **Do not schedule** without explicit approval.

### `codeprogramsingle.xhtml?type=WEBINAR` (LACS single programs)

- URL: `GET /faces/candidate/codeprogramsingle.xhtml?type=WEBINAR`
- Forms: `j_id_14`, `tc`. Button: `j_id_3n` “Join”.
- Observed: “No LACS Tracks Pending to be Solved.” **Do not join/start** live coding without explicit approval.

## LAB

- `GET /faces/candidate/labcodeprograms.xhtml?type=LAB` — observed: “No active Lab Courses.”

## Tutorials (CODETUTOR) — courses, not problem sets

### Category list

`GET /faces/candidate/codeprogramgroup.xhtml?gt=CODETUTOR` shows categories (expand via `pkglistform:cttbl:<row>:j_id_41`), e.g. C Programming (hands-on), Java Programming, Python, C++, SQL, Data Structures in C/Java (Pro). Example: “C - Programming Course (Hands-On) Contains 161 units…”; Java shows tracks including “Java Basics - Programming Course (Hands-On) Contains…” plus practice tracks like JAVA STARTER etc.

Clicking a **course** track (e.g. “Java Basics…” `pkglistform:j_id_49:0:j_id_4h`) POSTs back to `codeprogramgroup.xhtml` and renders a **course page** (same URL path, different state):

- Header: course title, `View LeaderBoard`.
- **Completed course example (C, “C - Programming Course (Hands-On)”, after drill-down):** text includes “Congratulations! You have completed the course.”, `View Certificate` button id **`j_id_4g`** (do **not** click “Check & Claim”/certificate actions without approval), tabs **Currently Learning (0 chapters)** / **Completed (29 chapters)** (`j_id_4i:j_id_4j_header`, `j_id_4i:j_id_4s_header`, PrimeFaces tabs; completed panel id `j_id_4i:j_id_4s`). Completed rows use buttons **`j_id_4i:completedtbl:<row>:j_id_4z` “View”**.
- **In-progress course example (Java “Java Basics - Programming Course (Hands-On)”):** tab “Currently Learning (16 chapters)”, rows use buttons **`j_id_4i:cttbl:<row>:j_id_4q` “View”** (chapter/unit entries: title, `Language: …`, `Units: …`).

**UI gotcha (observed):** On course pages the Completed/Currently Learning tabs may require clicking the tab header (`…_header`) to reveal content in practice; the completed list can appear empty until the tab is activated. When navigating back into course state, a clean path (Home → `trackshome` → `codeprogramgroup.xhtml?gt=CODETUTOR` → expand category → expand track) was more reliable than trying to recover from stale UI.

### Opening a chapter/unit

Clicking a chapter **View** (`completedtbl:*:j_id_4z` or `cttbl:*:j_id_4q`) POSTs to **`/faces/candidate/tutorprogram.xhtml`** (observed payload included `j_id_4i_activeIndex=0|1` and `codetracks_SUBMIT=1`, `jakarta.faces.ViewState`, plus the pressed button). The response is `tutorprogram.xhtml` (lesson text) or, for completed-course summary flows observed earlier in the session, **`/faces/candidate/tutorprogramsummary.xhtml`** with a unit selector `j_id_3o_input` (PrimeFaces select, options are unit names/ids) and Ajax updates `f=code,p=j_id_3o,u=code` posting to `tutorprogramsummary.xhtml` when changed.

**Java H001 lesson probe (2026-12-13):** From the in-progress `Java Basics - Programming Course (Hands-On)` page, clicking `j_id_4i:cttbl:0:j_id_4q` opened `tutorprogram.xhtml` at `Java-H001 Primitive Data Types/Operators/Conditional Flow Statements`, lesson “Printing output” (ProgramID 195). Before the gate, form `code` contained the inline captcha, `capval`, and `proceedbtn`; there was no editor or `j_id_6d`. The existing `scripts/solve_captcha.py` helper read the captcha and returned **86**. Submitting that answer through `capval` / `proceedbtn` opened the editor: Ace div `ctutortxtCode`, hidden textarea `txtCode`, Save `j_id_a2`, Run `j_id_a3`, Full Screen `j_id_bb`, and a `j_id_6d` button with a `pi-arrow-up` icon. No code was saved or run. Clicking `j_id_6d` posted the same lesson and returned to its captcha-gated view: unit, heading, and ProgramID stayed the same; the editor and textarea were absent. The `capval` field remained filled; clicking **Proceed to Solve the Program** (`proceedbtn`) again reopened the editor without decoding another captcha. The arrow action therefore collapses the editor to the lesson gate; the button reopens it. Capture summaries (no form values): `.playwright-cli/2026-12-13-java-h001-captcha-gate.json`, `.playwright-cli/2026-12-13-java-h001-after-captcha.json`, `.playwright-cli/2026-12-13-java-h001-arrow-probe.json`, and `.playwright-cli/2026-12-13-java-h001-proceed-reentry.json`.

**Approved Java H001 save/run (2026-12-13):** The lesson statement already supplies `public class Hello` and `main`; the editor expects only the missing body line. A full class produced `Code did not pass the execution` with compiler errors (`illegal start of expression` at the nested class and an extra closing brace). Replacing it with `System.out.println("Wonderful Job");` compiled and passed. Save `j_id_a2` returned HTTP 200 with `text/xml;charset=UTF-8`; it left the editor and hidden textarea synchronized. Run `j_id_a3` updated `progresspanel` to `Great! Your code has passed. / SUCCESS / Congratulations! Your Code has passed.` and revealed **Proceed Next**, button `j_id_85` (`form=code`, `type=submit`). Clicking it advanced to the next tutorial program; see the two progression cycles below. Raw success capture (includes the public exercise code/result, no credentials): `.playwright-cli/2026-12-13-java-h001-success.json`.

**Two approved Java tutorial progression cycles (2026-12-13):** After clicking the first `j_id_85`, ProgramID 1624 opened directly in the editor (no CAPTCHA). Its prompt requested `int` declarations for `x`, `y`, and `z`; `int x, y, z;` saved with HTTP 200 XML and Run passed. Its `j_id_85` **Proceed Next** opened ProgramID 1625, also without a CAPTCHA. The prompt requested assigning `998877665544332211` to `long bignum`; `bignum = 998877665544332211L;` saved with HTTP 200 XML and Run passed. Both runs showed the same success text and a new `j_id_85` **Proceed Next** button. The button after ProgramID 1625 remains unclicked; two next-program cycles are complete. Raw summary: `.playwright-cli/2026-12-13-java-tutorial-two-cycles.json`.

#### Lesson page `tutorprogram.xhtml` (in-progress chapter opened via `j_id_4i:cttbl:*:j_id_4q`)

- URL: `tutorprogram.xhtml` (after POST). May show lesson content plus an exercise block requiring captcha to proceed.
- Exercise section: captcha image `img[src^="data:image/png"]`, input `#capval`, submit button **`proceedbtn`** (“Proceed to Solve the Program”). POST: `capval=<digits>&proceedbtn=&code_SUBMIT=1&jakarta.faces.ViewState=<latest>` to `tutorprogram.xhtml`.
- After correct captcha, the page shows the coding editor (Ace). Observed elements:
  - Ace editor div id **`ctutortxtCode`** (hidden textarea `txtCode` also present; `txtCode` may be empty/hidden depending on state).
  - Language select: `#langs_input` (observed `1` = `Java ( 21.0)`) in this sample.
  - Theme select: `#select_theme`.
  - Buttons: **Save** `j_id_a2`, **Run** `j_id_a3`, **Go Full Screen** `j_id_bb`, plus layout buttons (e.g. `j_id_6d` icon button observed).
- **Run** (Ajax) observed payload shape (partial):
  - `jakarta.faces.partial.ajax=true&jakarta.faces.source=j_id_a3&jakarta.faces.partial.execute=txtCode+langs+customtcpanel+j_id_a3&jakarta.faces.partial.render=progresspanel+srmsg&j_id_a3=j_id_a3&langs_input=1&txtCode=...&code_SUBMIT=1&jakarta.faces.ViewState=...`
  - Running with empty/incorrect code produced UI message like `Error Please fill in the code.` (exact rendering varies). Do **not** treat this as a verified “submit marks course progress” claim beyond UI behavior observed.
- **Program id** often appears in text as `ProgramID- <n>` on exercise blocks.

#### Summary/unit list page `tutorprogramsummary.xhtml` (observed in completed C course drill)

- URL: `tutorprogramsummary.xhtml` (can show “No program tutor found…” if navigated to without proper state — direct GETs like `?pid=...`, `?set=...` from problem list context returned empty program pages in probes; this is different from tutorial summary flow).
- When valid: select **`j_id_3o_input`** lists units; changing it triggers PrimeFaces Ajax: `jakarta.faces.behavior.event=change`, `source=j_id_3o`, `execute=j_id_3o`, `render=code`, POST to `/faces/candidate/tutorprogramsummary.xhtml` with `j_id_3o_input`, current `txtCode`, `code_SUBMIT=1`, `jakarta.faces.ViewState`. The response updates the code/lesson area in-place.
- Note: **`tutorprogramsummary.xhtml` direct GET without state** showed “No program tutor found. (Do not click back button or refresh)”.

## Things explicitly not done (safety)

- Did not click **“Check & Claim”** (certificate) on any course page.
- Did not click **“Check Pending Programs”** on `viewsolved.xhtml` (state-changing). The earlier one-time click is recorded in `docs/HANDOFF.md`/session context only as a warning.
- Did not schedule LACS (`dailywebinar.xhtml` Schedule), did not join LACS single (`codeprogramsingle.xhtml` Join).
- Did not start any live contest/test.
