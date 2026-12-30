# Step 5 — Profile / stats / leaderboards / certificates

Status: **mapped (read-only)**. Every page below was opened, inspected, and (where it is a datatable) paged through end-to-end. State-changing actions (**Check & Claim**, **Analyse Now**, profile form submits) were not executed; the profile re-auth gate and change-password form are mapped and `profile change-password` is implemented with offline tests (live submit awaits explicit approval).

## URLs

| Page | URL | Notes |
|---|---|---|
| Home | `/faces/ui/profile.xhtml` | notices + previous login only |
| Header stats | every authenticated page | 6-cell table, first `<table>` on the page |
| My profile | `/faces/candidate/manageprofile.xhtml` | **password re-auth gate**; unlocked change-password form mapped |
| Public resume | `/faces/resume.xhtml?id=<uid>&key=<token>` | reached from `http://www.skillrack.com/profile/<uid>/<token>` (302 → resume) |
| Reports hub | `/faces/candidate/reporthome.xhtml` | links to the 4 reports below |
| MCQ report list | `/faces/candidate/reportcenter.xhtml` | scored exams + per-exam detail |
| Code test reports | `/faces/candidate/codereportcenter.xhtml` | list + per-test summary |
| Score (strength/weakness) | `/faces/candidate/scoreanalysis.xhtml` | last computed analysis + `Analyse Now` |
| Time analysis | `/faces/candidate/timeanalysis.xhtml` | form → time-consuming questions |
| MCQ leaderboard | `/faces/candidate/leaderboardmcq.xhtml?RT=CUMULATIVESCORE` | 968 rows |
| Code leaderboard | `/faces/candidate/leaderboardtest.xhtml?RT=codetest` | 974 rows |
| Daily Challenge leaderboard | `/faces/candidate/leaderboarddailychallenge.xhtml?RT=DAILYCHALLENGE` | 1000 rows |
| Daily Test leaderboard | `/faces/candidate/leaderboarddailychallenge.xhtml?RT=DAILYTEST` | 1000 rows |
| Medals / reputation | `/faces/ui/reputation.xhtml` | own medals, branch ranking, team ranking, student table |
| Certificates | `/faces/candidate/certificates.xhtml` | obtained (print) + pending (details/claim) |

All authenticated pages share the chrome: wrapper forms `j_id_14` (top nav) and `j_id__v_0` (view state), then one page form. Session is the persistent browser profile (see `01-login.md`).

## Header stats strip

A table rendered at the top of every authenticated page. Order is fixed; icons carry the meaning:

```
trophy  0/5      school 3      gold 0      silver 0      bronze 173      flag 68866
```

| Icon (`i.icon`) | Value observed | Meaning (confirmed on resume) |
|---|---|---|
| `ion-md-trophy` | `0/5` | level in the current tier (resume shows total `LEVEL 0/10` — different denominator, same "0") |
| `ion-md-school` | `3` | certificates obtained (resume: `3 CERTIFICATE(S)`) |
| `ion-md-medal` orange | `0` | gold medals |
| `ion-md-medal` grey | `0` | silver medals |
| `ion-md-medal` brown | `173` | bronze medals |
| `ion-md-flag` brown | `68866` | overall rank |

Also in the chrome: `Valid Till: 31-May-2028` (subscription/account validity). The trophy/school mapping is inferred from the resume stats, not from an explicit label.

## Home (`/faces/ui/profile.xhtml`)

Only notices and the previous-login timestamp:

```
[notices: Telegram group, YouTube channel]
Previous login: <timestamp>
```

No stats, no forms of interest. Not a data source.

## My profile (`/faces/candidate/manageprofile.xhtml`) — gated

Immediately renders a password re-authentication gate:

- form `j_id_3i`
- password field `j_id_3i:j_id_3l`
- submit `j_id_3i:j_id_3m` (`Proceed`)

The profile editor is **not** rendered until that password is submitted (see `01-login.md` for the confirmed gate payload). After unlocking (probed read-only 2026-12-22) the page renders several independent forms: change password `j_id_3u`, password recovery email `j_id_42`, a select form `j_id_4g`, and `j_id_67`. Only the change-password form is mapped; the rest of profile *editing* remains out of scope / do not automate.

### Change password (unlocked page)

Live-verified form structure (2026-12-22):

- form `j_id_3u`, action `/faces/candidate/manageprofile.xhtml`, own ViewState
- `j_id_3u:j_id_3x` password, placeholder `New Password`, maxlength 25
- `j_id_3u:j_id_3y` password, placeholder `Repeat New Password`, maxlength 25
- `j_id_3u:j_id_3z` submit button `Change Password`
- hidden `j_id_3u_SUBMIT=1`, message div `j_id_3u:msg` (`ui-messages ui-widget`)

Button onclick (live): `PrimeFaces.ab({s:"j_id_3u:j_id_3z",f:"j_id_3u",u:"j_id_3u:msg"});return false;`

The browser submit is therefore an Ajax partial POST to the same URL on form `j_id_3u`:

```
jakarta.faces.partial.ajax=true
jakarta.faces.source=j_id_3u:j_id_3z
jakarta.faces.partial.execute=j_id_3u
jakarta.faces.partial.render=j_id_3u:msg
j_id_3u:j_id_3x=<new password>
j_id_3u:j_id_3y=<repeat new password>
j_id_3u:j_id_3z=
j_id_3u_SUBMIT=1
jakarta.faces.ViewState=<from j_id_3u>
```

The component ids are JSF-generated, so the CLI discovers the form and fields by the two placeholders and reads source/execute/render from the button onclick, using the ids above only as fallbacks. The response update for `j_id_3u:msg` carries the message: `ui-messages-error`/fatal (or failure wording such as mismatch/invalid) is a rejection, while info/wording success means the password changed. **The submit itself was not executed live** (state-changing); the payload is derived from the live form markup + PrimeFaces Ajax contract and covered by mocked-transport tests.

CLI/lab: `skillrack-cli profile change-password [--ask-password] [--yes]` — uses the stored password for the gate, prompts twice for the new password with `getpass`, saves the session, then updates the stored password (`credentials.update_password`, both the remembered login id and canonical `login_id`); library `Skillrack.change_password(new_password)`. Validation: non-empty, ≤ 25 characters, repeated value must match (also checked client-side before submitting). `--yes` is required to confirm the state-changing submit (no `--yes` fails before any request).

## Public resume (`/faces/resume.xhtml`)

`http://www.skillrack.com/profile/<uid>/<token>` redirects to:

```
https://www.skillrack.com/faces/resume.xhtml?id=<uid>&key=<token>
```

The page is **public** (the same URL also serves anonymous visitors with the site toolbar), so a resume can be fetched without cookies if you hold `uid + key`. Do not commit a real token.

Content: name, roll/reg number, branch, college, year, gender, then `PROGRAMMING SUMMARY` with 16 `.statistic` blocks:

```
RANK 68866 | LEVEL 0/10 | GOLD 0 | SILVER 0 | BRONZE 173
PROGRAMS SOLVED 513 | CODE TEST 38 | CODE TRACK 117 | DC 0 | DT 0 | CODE TUTOR 358
C 250 | PYTHON3 247 | SQL 12 | JAVA 3 | CPP23 1
3 CERTIFICATE(S)
```

Each certificate line is `Title`, `DD-MM-YYYY HH:MM`, and its public verification URL. This is the cheapest single-call snapshot of an account's whole stat block — prefer it over scraping the header strip.

## Reports hub (`reporthome.xhtml`)

Four links, no data:

| Link | Target |
|---|---|
| Scored Exams Report | `reportcenter.xhtml` |
| Code Test Reports | `codereportcenter.xhtml` |
| Strength/Weakness | `scoreanalysis.xhtml` |
| Time Analysis | `timeanalysis.xhtml` |

### MCQ reports (`reportcenter.xhtml`)

**List**: datatable `exam:tbl`, form `exam`, columns `Test Name | Score | Scored Date`. Each row's name cell includes an inline `REFID: <n>`. The `View` control is an anchor, not a button:

```
id   exam:tbl:<row>:j_id_40
href #
onclick PrimeFaces.addSubmitParam('exam',{'exam:tbl:<row>:j_id_40':'…'}).submit('exam');return false;
```

This is a **full form POST**, not Ajax — the URL stays `reportcenter.xhtml` and the page re-renders as the detail. Observed list: 5 scored exams (table is not paginated at this size).

**Detail** (same URL, form `exam`): exam name, total time, scored date/time, time consumed, topic bars (`Questions/Correct/Partial/Wrong`), percentage + verdict, then a question table `qlist_tbl` with per-question:

```
Q<n>) <secs> secs | <score>/<max> | (REF=<id>) : <question text> | <options> | View Solution | Difficulty Info
```

Row controls:
- `qlist_tbl:<row>:j_id_8e` — `View Solution` (client-side reveal)
- `qlist_tbl:<row>:j_id_8o` — `Difficulty Info`

No "go back" link is required; re-`GET` the list URL.

### Code test reports (`codereportcenter.xhtml`)

List header text: `10 code tests found.` Datatable `tbl` (form `j_id_3i`), effectively one column; block text per row:

```
VEC 7th Oct Test (ScheduleId- 29497)(Id- 14846797)
7-Oct-2026 08:40 to 7-Oct-2026 16:00
View
```

`View` is a **button** `tbl:<row>:j_id_3y` → full POST that renders a summary panel `j_id_47` below the list:

```
<NAME>  Total Challenges: 5  Solved: 5  Points: 50  Resume Count: 1
```

The `<row>` is the datatable's **global** row index, not the page slot: at
`tbl_first=1` the button is `tbl:1:j_id_3y` (verified 2026-12-20), so a fixed
`tbl:0:j_id_3y` only works for the first row. `Total Challenges` is a
comma-joined list of per-set counts (`2,4`, `1,1,1,1`); the real challenge
count is their sum (e.g. `4,2` with Solved 6 / Points 60). The pagination
partial renders `reportpanel` as an empty placeholder, so the summary exists
only after pressing `View`; the full-page View response carries a fresh
ViewState that the next pagination POST can use.

No per-challenge list, no code, no answers — the code report detail is only this summary row. The list is Ajax-paginated at **one row per page** (`tbl_rows=1`):

```
jakarta.faces.partial.ajax=true
jakarta.faces.source=tbl
jakarta.faces.partial.execute=tbl
jakarta.faces.partial.render=reportpanel+tbl
jakarta.faces.behavior.event=page
jakarta.faces.partial.event=page
tbl_pagination=true
tbl_first=<0-based index>
tbl_rows=1
tbl_skipChildren=true
tbl_encodeFeature=true
j_id_3i_SUBMIT=1
jakarta.faces.ViewState=<ViewState>
```

### Score analysis (`scoreanalysis.xhtml`)

Renders the **last computed** analysis with a timestamp (`Previous Analysis at: 25-Mar-2026 20:26`) and cards of the form `Topic / Correct = N / Wrong = M`, plus sub-topic cards annotated `STRONG` or `WEAK`.

- Recomputation control: `Analyse Now` = `report:j_id_3o` (form `report`). **Not clicked** — it is a state-changing recompute.
- Without recomputation the page is a read-only snapshot. Values are server-rendered text; no datatable.

### Time analysis (`timeanalysis.xhtml`)

Form `report` with three selects and a submit:

| Control | Name | Default | Options |
|---|---|---|---|
| max average time (mins) | `report:j_id_3p_input` | `1` | 1–5 |
| max average time (secs) | `report:j_id_3w_input` | `30` | 5–55 step 5 |
| recent tests to include | `report:j_id_4a_input` | `25` | 5–50 step 5 |
| submit | `report:j_id_4l` | — | `Show Time Consuming Questions` |

Submitting renders datatable **`report:timeconsumingqnstbl`** (10 pages), columns `Question Description | Time Spent | Topic | Sub-Topic`, e.g. `9 mins 44 secs`. Reloading the page discards the result — the table only exists after the POST. This is a read-only compute, safe to call.

## Leaderboards

The code/MCQ boards use the **same** datatable contract: id `statustbl`, form `status`, and `data-ri` is the **global** row index (it continues across Ajax pages: `first=100` returns `data-ri="100"…199`), so **rank = `data_ri + 1`** on a descending-sorted board.

### MCQ (`leaderboardmcq.xhtml?RT=CUMULATIVESCORE`)

- Columns: `Name | Branch | Registration / Roll Number | Cumulative Score`
- 100 rows/page, **10 pages, 968 rows total**, sorted desc by score.
- Header note: `Update Frequency: Every 24 hours`; scores may exclude tests scheduled by a different college's TPO account.
- Own entry: personal details intentionally not recorded here (name/branch/id/score removed 2026-12-15).

### Code (`leaderboardtest.xhtml?RT=codetest`)

- Columns: `Name | Branch | Registration / Roll Number | Challenges Solved`
- 100 rows/page, **10 pages, 974 rows total**, sorted desc.
- `Last updated on: 13-Dec-2026 00:01`
- Own entry: **rank 12, 38 solved** (the tail of the list contains 0-solved rows).

### Daily Challenge / Daily Test (`leaderboarddailychallenge.xhtml?RT=DAILYCHALLENGE|DAILYTEST`)

Same fetch contract as the code board, but the ranking datatable id is
`j_id_40:statustbl` (the daily board renders its ranking table inside a
tabview, so the id is `j_id_40`-prefixed). Form `status`, form marker
`status_SUBMIT`.

- URL: `/faces/candidate/leaderboarddailychallenge.xhtml?RT=DAILYCHALLENGE`
  (DC) and `...?RT=DAILYTEST` (DT). Reached before completing DC/DT from the
  challenge page link `LeaderBoard & Prev Day Solution`.
- Columns: `#` (profile pic), `Name`, `Challenges Solved`, `College`,
  `Branch`. Rows: 100/page, **10 pages, 1000 rows total**, sorted desc by
  solved count.
- Row shape (differs from the code boards): `[profile pic, name, solved
  count, college, branch]`. Rank rule is the same: `first + data-ri + 1`.
- The page also shows a "Recent Daily Challenges" list (datatable
  `progsoltbl`, program name + "Solved Count", View Solutions buttons).
  It is not part of the CLI leaderboard (no rank column). Its `View
  Solutions` buttons POST `progsoltbl:<row>:j_id_3w=+View+Solutions` on
  form `status`, returning a per-program solutions page at the same URL
  (form `j_id_4z`, datatable `j_id_4z:j_id_51`, 10 pages) — solutions,
  not a rank; not scraped.
- Own entry: the daily ranking rows carry no registration/roll number,
  so the `own_roll` "you" marker cannot match.

#### Two ranking tabs (live 2026-12-21)

The daily tabview `j_id_40` contains two ranking datatables:

| Tab | Datatable id | Rows (2026-12-21) |
|---|---|---|
| `Ranking - All Time` | `j_id_40:statustbl` | 10 pages / 1000 rows |
| `Ranking - Past 7*24 Hours` | `j_id_40:recentstatustbl` | 2 pages / 200 rows (DC & DT) |

- Same URL, form `status`, `status_SUBMIT` marker, row shape and
  `parse_rows(daily=True)`; no second parser.
- Only All Time is in the initial GET HTML; the recent tab is lazy-rendered.
  Before paginating it, POST a tab-switch Ajax on form `status` with:
  `jakarta.faces.partial.ajax=true`, `jakarta.faces.source=j_id_40`,
  `primefaces.ignoreautoupdate=true`, `jakarta.faces.partial.execute=j_id_40`,
  `jakarta.faces.partial.render=j_id_40`, `j_id_40=j_id_40`,
  `j_id_40_contentLoad=true`, `j_id_40_newTab=j_id_40:j_id_4i`,
  `j_id_40_tabindex=1`, `j_id_40_activeIndex=1`, `status_SUBMIT=1`,
  ViewState. The `j_id_40` update holds page 1 (100 rows) + fresh ViewState.
- Then paginate with the normal datatable payload using table id
  `j_id_40:recentstatustbl` (`first=100` -> ranks 101-200; `first=200` ->
  empty update).
- CLI: `leaderboards --type dailychallenge|dailytest --ranking all|recent`
  (library `fetch_board(..., ranking="recent")`; interactive menu adds
  `dailychallenge (recent)` / `dailytest (recent)`). Default `all` unchanged.

### Direct Ajax page fetch (what the CLI should use)

No filter column and no REST endpoint — page by POSTing the same URL:

```
POST /faces/candidate/leaderboardmcq.xhtml?RT=CUMULATIVESCORE   # CLI form; the browser's own POST drops the query (see 14-network-verification.md)
Content-Type: application/x-www-form-urlencoded; charset=UTF-8
Faces-Request: partial/ajax
X-Requested-With: XMLHttpRequest

jakarta.faces.partial.ajax=true
jakarta.faces.source=statustbl
jakarta.faces.partial.execute=statustbl
jakarta.faces.partial.render=statustbl
statustbl=statustbl
statustbl_pagination=true
statustbl_first=<N>            # 0,100,200,…
statustbl_rows=100
statustbl_skipChildren=true
statustbl_encodeFeature=true
status_SUBMIT=1
jakarta.faces.ViewState=<ViewState>
```

Response is a `<partial-response>` whose payload is:

```
<update id="statustbl"><![CDATA[ <tr data-ri="N"> … </tr> … ]]></update>
```

Paging stops when the update contains 0 rows. At 100 rows/page the final page holds the remainder (68 / 74), so use the row count, not the paginator label, for totals. The `_rows` value must equal the datatable's configured page size (100 on all four boards, live-verified 2026-12-20): any other value returns an empty update plus a viewexpire redirect.

The initial `GET` must be authenticated; the ViewState only has to be the newest one from the rendered page. Same POST works for `leaderboardtest.xhtml?RT=codetest` (identical param names, same `status` form). The daily boards swap the table id to `j_id_40:statustbl` in every Ajax param (`jakarta.faces.source`, `..._execute`, `..._render`, `<id>=<id>`, `<id>_pagination`, …); the recent daily tab uses `j_id_40:recentstatustbl` after its tab-switch POST.

## Medals / reputation (`/faces/ui/reputation.xhtml`)

Form `repute`; three sections.

**Your Medals** — `GOLD 0 | SILVER 0 | BRONZE 173` (matches resume).

**Branch Medal Ranking** — static text cards, one per branch, e.g.:

```
CSE   0 GOLD  0 SILVER  109525 BRONZE
IT    0 GOLD  0 SILVER   35417 BRONZE
AI    … 26729 · ECE … 21190 · CSC … 13575 · EEE … 4691
EIE … 3790 · MECH … 1297 · AUTO … 776 · CIVIL … 475
```

**Teams Medal Ranking** — static cards grouped by branch team, with staff names, e.g. `CSE B 0/0/29242 — Ms.Aarthi/Dr.Pritto/Ms.Shruthi`. Order is by bronze count desc. These two rankings have no datatable/pagination — parse the cards.

**Student medal table** — datatable `rptbl` (form `repute`), 50 rows/page, **10 pages, 962 rows**, filterable, columns `Name | Medals`.

- Name cell: `NAME\nBRANCH\nREGN`; Medals cell is a nested table:
  `trophy <level>/10 | school <n> | orange <gold> | grey <silver> | brown <bronze>`.
- Filter input `rptbl:j_id_44:filter` (type `search`), debounced — each keystroke fires the filter Ajax.
- **Filter semantics: first name token only, case-insensitive.** A first-name token matches rows; a full name (`FIRST L`) or a roll number (`123456789012`) returns `No records found.` (live-probe counts with real names omitted for privacy). This is a server-side filter quirk, not a bug in the client; do not promise full-name or roll-number search.
- Filter Ajax payload:

```
jakarta.faces.partial.ajax=true
jakarta.faces.source=rptbl
jakarta.faces.partial.execute=rptbl
jakarta.faces.partial.render=rptbl
rptbl=rptbl
rptbl_filtering=true
rptbl_encodeFeature=true
rptbl:j_id_44:filter=<text>
repute_SUBMIT=1
jakarta.faces.ViewState=<ViewState>
```

- Pagination Ajax payload (confirmed):

```
…same head…
rptbl=rptbl
rptbl_pagination=true
rptbl_first=<N>       # 0,50,100,…
rptbl_rows=50
rptbl_skipChildren=true
rptbl_encodeFeature=true
rptbl:j_id_44:filter=<text or empty>
repute_SUBMIT=1
jakarta.faces.ViewState=<ViewState>
```

A 962-row scan via this payload is clean: 19 full pages of 50 + 12 on the last page.

**Student search form** — `ssform` contains a hidden results table `ssform:ssresulttbl` (columns `Name | Branch | University Regn Number`) rendered with `visibility:hidden` and `No records found.`. No input/trigger for it was found on the page; treat as an unused widget until a trigger is observed.

### Live-verified structure (2026-12-16 probe) + implementation

- Initial GET: forms `repute`/`ssform`; datatable `rptbl` (tbody `rptbl_data`),
  50 rows/page, 962 total (paginator `rows:50,rowCount:962`).
- Section cards: "Your Medals" (own gold/silver/bronze), "Branch Medal
  Ranking" (10 branch cards), "Teams Medal Ranking" (17 team cards, staff
  shown as slash-separated names).
- Student row cells: td0 = `NAME <br> BRANCH <br> REGN`;
  td1 = nested table `0/10 | school | gold | silver | bronze` (absolute
  `data-ri` indices in Ajax fragments).
- Filter input id is JSF-generated: `rptbl:j_id_44:filter`
  (discover via `id="rptbl:...:filter"`; constant fallback in code).
- `rptbl_rows=50` is the only page size the server honors (5/10/25/100 →
  empty update). Filtered scans ignore first/rows (server quirk; single
  page). Combined filter+pagination is not possible.
- Implemented (read-only): package `skillrack/medals/`
  (`models`/`parse`/`fetch`), CLI `skillrack-cli medals
  [--students] [--page N | --all] [--rows 50] [--filter TEXT]`,
  library `Skillrack.medals(**kwargs)`.

## Certificates (`/faces/candidate/certificates.xhtml`)

One form `status`. Three blocks:

**QR / public profile** — `QR CODE - Copy Image and include it in your Resume.` plus link
`http://www.skillrack.com/profile/<uid>/<token>` (`View Your Profile`). The QR is a client-side image; the profile link is the useful datum. Redact `<token>` in docs/commits.

**Obtained** — datagrid `cttbl` (3 cards here). Card text: `<course>`, `Completed on: DD-MMM-YYYY HH:MM`, `Print`. Print button ids `cttbl:<row>:j_id_4b`.

**Pending** — datagrid `pendingtbl`, 56 cards. Card text: `<course>`, `View Details` (`pendingtbl:<row>:detailsBtn`), `Check & Claim` (`pendingtbl:<row>:j_id_4i`). Course names include `SQL - Basics (Standard)`, `Java Basics - Programming Course (Hands-On)`, `C - 50 VERY-EASY CHALLENGES`, `Bronze Medals - 100`, `DAILY CHALLENGE - 600`, etc.

### Print (obtained certificate)

`Print` is a **submit button** (`cttbl:<row>:j_id_4b`, form `status`, `onclick=""`). Clicking it is a full POST that re-renders the same page with a certificate panel `printcertpanel` — **no navigation, no popup, no Ajax**. The panel markup is a print layout:

```
logo (cdn.skillrack.com/img/skillrack_logo.png)
Certificate of Completion
This is to certify that
<NAME>
has successfully completed
<COURSE>
on <DD-MMM-YYYY>
Verification URL:  www.skillrack.com/cert/<certId>/<key>   [QR image]
```

The QR in the panel is a PrimeFaces dynamic-content image request (`/faces/jakarta.faces.resource/dynamiccontent.properties?…pfdrt=qr&gen=qr&fmt=svg&qrec=L…`); it is not a stable URL, so take the verification URL from the text, not the image. Printing itself is the browser's own action (Ctrl+P / `window.print`), not a server endpoint.

### Certificate verification (public)

`https://www.skillrack.com/cert/<certId>/<key>` redirects to:

```
https://www.skillrack.com/faces/free/certificate.xhtml?t=cert&id=<certId>&key=<key>
```

Public, no session; body shows the same certificate wording plus site footer. This is the endpoint to use for verifying a certificate from a CLI.

### Pending detail (View Details)

`View Details` is an overlay panel content-load, not a page navigation. Exact Ajax POST:

```
POST /faces/candidate/certificates.xhtml
Content-Type: application/x-www-form-urlencoded; charset=UTF-8
Faces-Request: partial/ajax
X-Requested-With: XMLHttpRequest

jakarta.faces.partial.ajax=true
jakarta.faces.source=pendingtbl:<row>:detailsPanel
primefaces.ignoreautoupdate=true
jakarta.faces.partial.execute=pendingtbl:<row>:detailsPanel
jakarta.faces.partial.render=pendingtbl:<row>:detailsPanel
pendingtbl:<row>:detailsPanel=pendingtbl:<row>:detailsPanel
pendingtbl:<row>:detailsPanel_contentLoad=true
status_SUBMIT=1
jakarta.faces.ViewState=<ViewState>
```

Response updates `pendingtbl:<row>:detailsPanel` with the description text (e.g. SQL chapters covered). Note the source is the **panel**, not `detailsBtn` — `detailsBtn` only triggers the panel.

### Check & Claim — intentionally not executed

`pendingtbl:<row>:j_id_4i` is a state-changing POST (issues/records a certificate). **Do not automate or call without explicit user approval.** Payload shape is probably a full `status` form POST with the button id, but this is unverified by design.

## Request shapes summary

| Action | Type | Key params |
|---|---|---|
| Leaderboard page | Ajax POST | `statustbl_pagination=true`, `statustbl_first=N`, `statustbl_rows=100`, `status_SUBMIT=1` |
| Reputation filter | Ajax POST | `rptbl_filtering=true`, `rptbl:j_id_44:filter=<text>`, `repute_SUBMIT=1` |
| Reputation page | Ajax POST | `rptbl_pagination=true`, `rptbl_first=N`, `rptbl_rows=50`, `repute_SUBMIT=1` |
| MCQ report list → detail | full POST | `exam:tbl:<row>:j_id_40` + ViewState |
| Code report list → detail | full POST | `tbl:<row>:j_id_3y` + ViewState |
| Time analysis | full POST | `report:j_id_3p_input`, `report:j_id_3w_input`, `report:j_id_4a_input`, `report:j_id_4l` |
| Certificate print | full POST | `cttbl:<row>:j_id_4b` + ViewState |
| Certificate details | Ajax POST | `pendingtbl:<row>:detailsPanel_contentLoad=true`, render `…detailsPanel` |
| Change password | Ajax POST (live submit not executed) | source `j_id_3u:j_id_3z`, execute `j_id_3u`, render `j_id_3u:msg`, password fields + ViewState from `j_id_3u` |
| Certificate claim | full POST (unverified) | `pendingtbl:<row>:j_id_4i` — **do not call** |

All POSTs carry the newest `jakarta.faces.ViewState` and are form-encoded.

## CLI implication

Read-only commands are all cheap and implementable now:

- `skillrack resume --id <uid> --key <token>` — public resume parser (16 stats + certificates). No session.
- `skillrack cert verify <url|id/key>` — follow `/cert/<id>/<key>` to the public certificate page, print wording.
- `skillrack leaderboard mcq|code [--page N] [--all]` — Ajax pager above; rank = `first + row index + 1`.
- `skillrack medals [--students] [--filter <first-name>]` — reputation page; document the first-name-only filter.
- `skillrack certificates [--pending]` — parse `cttbl` / `pendingtbl` cards; never call claim.
- `skillrack stats mcq [--view <row>]`, `skillrack stats code [--view <row>]` — list + detail. `stats code` also presses every row's `View` while scanning, so each row prints its Total Challenges/Solved/Points/Resume Count (live-verified 2026-12-20); `--view N` uses the row's real global button id.
- `skillrack report score` — snapshot text (no `Analyse Now`).
- `skillrack report time --mins N --secs N --tests N` — POST and parse `report:timeconsumingqnstbl`; results are ephemeral, re-POST each time.
- `skillrack profile change-password [--ask-password] --yes` — change the account password (unlocks the gate first, updates the stored password; `--yes` required to confirm).

Keep the rest of `manageprofile` editing and `Check & Claim` out of the CLI until explicitly approved.

## Gotchas

- The leaderboard rank is `data-ri + 1`: `data-ri` is the **global** row index and continues across Ajax pages (page 2 returns `data-ri="100"`… — browser-verified 2026-12-25, see `14-network-verification.md`).
- Totals come from scanning pages, not from the paginator text (`10` is the number of page links, not rows).
- The `_data` id from PrimeFaces is attached to the **`<tbody>` element itself** (`.ui-datatable-reflow`), not to a `<table>`. Select rows as `#<id>_data > tr`; `querySelectorAll('tr')` also counts the nested medal table and doubles the row count.
- Reputation filter matches the first name only; full names and roll numbers return `No records found.` even though the rows exist in the 962-row scan.
- `Print` ≠ download: it POSTs and swaps the page to a print panel. If a CLI needs a PDF, render that panel (or use the public cert page) rather than expecting a file.
- Time analysis results vanish on reload; the datatable id `report:timeconsumingqnstbl` is only present after the submit.
- Score analysis shows a possibly stale snapshot (`Previous Analysis at: …`); `Analyse Now` is the only refresh and was not executed.
- Resume/certificate URLs embed a per-user token/key — redact in docs and logs.
- The MCQ leaderboard note says 24-hour update lag; the code board prints its last-updated timestamp. Do not treat either as live.
- `DC`/`DT` stats stay 0 because the daily challenge is still gated (see `03-daily-challenge.md`).

## Evidence

- Session `-s=skillrack` (headed + persistent profile), authenticated account (personal details removed), on 2026-12-13.
- Pages probed: `ui/profile`, `ui/reputation`, `candidate/manageprofile` (gate only), `candidate/certificates` (+ details overlay), `candidate/reporthome`, `reportcenter` (+ detail), `codereportcenter` (+ detail), `scoreanalysis`, `timeanalysis` (+ result), both leaderboards, plus the public `resume.xhtml` and `free/certificate.xhtml`.
- Ajax payloads captured from live `XMLHttpRequest.send` bodies; totals confirmed by paging to an empty response (968 / 974 / 962).
- 2026-12-22: unlocked `manageprofile.xhtml` read-only via stored session; change-password form/ids/onclick parsed live (no change submitted).
- Raw traces: `.playwright-cli/` (git-ignored). No certificate claim, no analysis recompute, no profile edit, no live password change.
