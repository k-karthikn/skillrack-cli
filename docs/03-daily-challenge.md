# Step 3 — Daily Challenge / Daily Test (DC / DT)

Status: **mapped + implemented (httpx only)**, live-verified 2026-12-20 on the
KARTHIKEYAN K account (now ≥600 solved; both DC and DT were available, solved
and are one-shot per day). No browser is used at runtime — see anti-cheat below.

## URLs and kinds

| Kind | Label | URL |
|---|---|---|
| `DC` | Daily Challenge (code) | `/faces/candidate/dailychallenge.xhtml?k=DC` |
| `DT` | Daily Test (code, not MCQ) | `/faces/candidate/dailychallenge.xhtml?k=DT` |

Both kinds are ordinary free-code programming programs (ProgramID e.g. 8400 /
8482, 4000 millisecs, C/CPP23/Java/Python3) on the same page template.

## Page states (detected in order)

1. **Eligibility gate** (seen 2026-12-13 at 512 solved): no challenge markup,
   only `You must have solved at least 600 programs other than DC/DT. Please
   solve Tutorials, Tracks programs. You have solved only 512`. Server-side
   guard; no bypass. CLI raises `DailyNotEligible(required, solved)`.
2. **Challenge page**: form `code` with ribbon `DAILY CHALLENGE` / `DAILY TEST`,
   `ProgramID- <id>`, title, statement, time limit; base64 captcha PNG
   `<img id="j_id_4y">` + input `capval` + `proceedbtn` (`Proceed to Solve the
   Program`, Ajax `s=proceedbtn f=code p=proceedbtn,capval u=programgrid,ptosolve`).
   It also has the `LeaderBoard & Prev Day Solution` link to
   `/faces/candidate/leaderboarddailychallenge.xhtml?RT=DAILYCHALLENGE` (or
   `RT=DAILYTEST`) — the daily leaderboard is readable before completing
   (two ranking tabs incl. Past 7*24 Hours; see `05-profile-stats.md`).
3. **Unlocked editor** (after correct captcha; same URL, form `code`, no
   `capval`): see editor table below.
4. **Completed card**: after a real Run succeeds, later GETs return only
   `<b>You have already completed the daily challenge/test. </b>` (no ProgramID,
   no captcha, no form `code`). DC and DT complete independently; DC solved
   first left DT still available. CLI `daily show` reports "already completed
   today" (exit 0); `open`/`solve` raise `DailyCompleted` (exit 1).

## Captcha → editor POST (full form POST, verified live)

```
POST /faces/candidate/dailychallenge.xhtml
capval=<answer>&proceedbtn=&code_SUBMIT=1&jakarta.faces.ViewState=<form code VS>
```

Returns the editor HTML (HTTP 200, ~34–35 KB). Captcha arithmetic PNGs decode
with the shared bitmap decoder; the shared manual fallback (`CaptchaRequired`)
applies unchanged. Wrong-captcha path uses the same generic check as
`codeprogram.xhtml`.

## Unlocked editor (live 2026-12-20)

Same layout as the free codeprogram editor except the textarea **name/id is
generated per page load**, not `txtCode`:

| Item | DC observed | DT observed |
|---|---|---|
| code textarea | `nzqydny1797758772869` inside `#codediv` | `ipoffcu1797758802263` |
| Save button | `j_id_98` | `j_id_98` |
| Run button | `j_id_99` | `j_id_99` |
| snapshot poll | `snappoll` (30 s) | `snappoll` |

- Save onclick: `p="<code>,j_id_98"`, `u="srmsg"`.
- Run onclick: `p="<code>,langs,customtcpanel,j_id_99"`,
  `u="progresspanel,srmsg"`.
- Snapshot poll: `s=snappoll f=code p="<code>,snappoll" u="<code>,srmsg"`.
- `langs_input`: `2` C (selected), `9` CPP23, `1` Java 21, `7` Python3.
- Custom test toggle `customtc_input` / `customtc` → `customtcpanel` as on
  `codeprogram.xhtml`. Idle monitor `j_id_9b` timeout 900000 (15 min). No
  countdown timer widget; only the 4000 ms execution limit.

Solver generalization (`skillrack/solver`): `Editor.code_field` carries the
discovered textarea name; snapshot/Save/Run payloads use it instead of the
hardcoded `txtCode`.

## Run / Save results (live)

- **Save** (DT, 2026-12-20): Growl `Code saved successfully.`
- **Custom run** (DC, 2026-12-20): `Custom test case has passed. SUCCESS` +
  standard "You have executed a custom test case…" — nothing marked completed.
- **Real run** (DC 8400, DT 8482, C solutions passing examples, 2026-12-20):
  `Great! Your code has passed. SUCCESS` / `Congratulations! Your Code has
  passed.` / `Proceed Next` — same terminal text as codeprogram. After each,
  that kind's GET returned the completed card (one completion per day per
  kind). No separate Submit button exists.
- Timing: run is async (initial "Please wait…", then the partial's poll id,
  5 s polls of `progresspanel hintsoln`), identical to codeprogram.

## Anti-cheat watchers (critical — do NOT mirror in a browser)

The challenge page installs client-side focus/fullscreen watchers:

```js
window.onblur = function () { document.getElementById("mp1").click(); };
window.onresize -> if (!screenfull.isFullscreen) PF('fscrDlg').show();
fscr() -> screenfull.request();   // proceedbtn onclick calls fscr()
```

- `mp1` is a hidden full-form submit button (`OnBlur`). Its server-side effect
  was **not** probed (posting it risks voiding the attempt); treat any blur /
  tab switch as potentially cancelling the page.
- Dialog `j_id_ag` (`fscrDlg`) + `j_id_ah` "Go Full Screen" enforce fullscreen.
- Consequence: CLI daily commands are **httpx-only** and never send `mp1`; the
  `watch` browser mirror is intentionally not wired for daily. Do not drive
  the daily page in a visible/automated browser or navigate away from it while
  a challenge is open.

## CLI / library

```
skillrack-cli daily show [--kind DC|DT] [--captcha-out FILE|--captcha-dir DIR]
skillrack-cli daily open [--kind DC|DT] [--captcha N]
skillrack-cli daily solve [--kind DC|DT] --file SOL.c [--lang C] [--save-only]
                          [--custom-input/--custom-expected ...]
```

Library facade: `site.daily(kind)`, `site.open_daily(kind, captcha_answer=...)`,
`site.solve_daily(kind, code=..., custom=...)`; package `skillrack.daily`.
A real `daily solve` run without `--custom-*` submits today's attempt and
marks it completed — require explicit approval, as with any real Run.

## Evidence

- 2026-12-20 live probes with the stored httpx session (cookies from
  `login`); raw HTML dumps in `lab/daily/` (git-ignored, local).
- `tests/test_daily.py` + `tests/fixtures_daily.py` cover gate, completed
  card, captcha POST, dynamic code field payloads, CLI parsing/show, facade.
