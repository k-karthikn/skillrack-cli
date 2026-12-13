# Step 4 — Contests / Code-MCQ Tests

Status: **partially mapped — no live test available to this account, and per user instruction no test was scheduled or started.** List, schedule pages, and past-event reports mapped read-only.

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
- Live test participation (start, questions, timer, submit) is **unmapped** and gated on having a scheduled test. Do not implement blind; schedule one with user approval and map it separately.
- `TT` parameter values beyond `ALL` are unverified (likely filters such as code vs MCQ — confirm later).

## Evidence

- Live probes in session `-s=skillrack` (headed + persistent), 2026-12-13, authenticated account.
- Pages visited: `testhome?TT=ALL`, `selfschedule.xhtml`, `selfschedulecode.xhtml`, `completedevents.xhtml` (+ one report).
- No test scheduled, started, or modified. Raw traces: `.playwright-cli/` (git-ignored).
