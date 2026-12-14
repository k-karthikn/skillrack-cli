# AGENTS.md — skillrack-cli

Working agreement for any agent (or human) contributing to this repo. Read this before touching the browser or the docs.

## 1. Objective

Build a CLI for **skillrack.com** (`skillrack` package, entry point `skillrack_cli:main`, Python ≥ 3.13, uv).

Method: **map the site first, code second.** Every area is explored in a real browser, written down as evidence in `docs/`, and only then implemented. Nothing is guessed.

Engine choice (httpx / Playwright / hybrid) is decided **after** mapping, based on evidence — not up front.

## 2. Golden rules

1. **One step at a time.** Do not start the next area until the current one works ~90–99%.
2. **Visible browser, always.** The user watches the window and gives feedback. Never hide it, never leave it closed without saying so.
3. **Evidence over assumption.** Every claim in `docs/` must come from a live request/response or DOM inspection, not from memory of how sites "usually" work.
4. **No secrets in the repo.** No passwords, no cookie values, no `JSESSIONID`/`AWSALB*` contents printed or committed.
5. **Ask before destructive/irreversible actions** (closing the browser, submitting a solution that marks a problem solved, changing account state).
6. Small, honest docs. No forced brevity, no padding. Include the payloads and component IDs someone would need to redo it.
7. **Out of scope — do not test, analyze, or implement** (user decision, 2026-12-13): Code/MCQ test implementations, Prime content, paid events, live assisted coding sessions (LACS), the Telegram group, buy plans, the CTC indicator, articles, and Help. These live on the homepage (`/faces/ui/profile.xhtml`), including the cards:
   - “PLEASE JOIN New SkillRack Telegram Group — After joining please solve the CAPTCHA challenge by Rose. The invite link is https://telegram.me/joinchat/e1fAGsrU76I2YmVl”
   - “SkillRack YouTube - Swap using XOR — How to [swap] two integer values using Bitwise XOR? Please watch at https://youtu.be/TtVvGrth6h0”

## 3. Browser session protocol (learned the hard way — do not repeat the mistake)

The live login lives in the **persistent Chromium profile**, not in `.auth/auth.json`:

```
~/.cache/ms-playwright/daemon/<daemon-hash>/ud-skillrack-chromium
```

### Open (once)

```sh
playwright-cli -s=skillrack open https://skillrack.com/faces/ui/profile.xhtml --headed --persistent
```

### Navigate (always)

```sh
playwright-cli -s=skillrack goto <url>
```

### Never do this

```sh
playwright-cli -s=skillrack open <url>     # ❌ restarts the browser
```

That call relaunches Chromium **headless with a temp profile** (`/tmp/playwright_chromiumdev_profile-*`). Result: window disappears, cookies are gone, user is silently logged out. This already cost a session once.

- `--headed --persistent` **only** on the very first `open`, and only when the browser is not running.
- Subsequent navigation: `goto`. Page inspection: `eval` / `run-code`.
- Check state before assuming: `playwright-cli -s=skillrack eval "() => ({url:location.href, loggedIn:(document.body?.innerText||'').includes('Logout')})"`
- If the user says the browser isn't visible, run `ps -eo pid,args | grep -i chromium | grep -v grep` and look for `--headless` and the `--user-data-dir`. Do not argue; verify.

### Login form 404 fix (re-apply after any browser restart)

The login form's relative `action="j_security_check"` resolves to a 404 path. Inject a persistent init script via `run-code` that rewrites the form action to `https://skillrack.com/j_security_check`, then reload. See `docs/01-login.md`.

### Session state

- `.auth/auth.json` is a snapshot for reference/backup; it is **not a renewable credential**. `JSESSIONID` is session-scoped, so `state-load` into a fresh profile does not log you in.
- The persistent profile only preserves the session **while the server session is alive**. Observed: reopened after ~82 min idle → cookie still present but rejected → login page. Plan around idle timeouts.
- The user logs in manually. Never ask for or store their password. Never brute-force guesses (lockout risk).
- If the visible SkillRack login page already has credentials populated, clicking **Login** is authorized and does not require waiting for the user. If credentials are not populated, leave the fields untouched for the user to enter them.
- Refresh the snapshot with `state-save .auth/auth.json` after meaningful session changes.

### Captcha

Arithmetic image captchas are decoded locally, not treated as a blocker:

```sh
echo "<base64-png>" | python3 scripts/solve_captcha.py -   # prints the answer
python3 scripts/solve_captcha.py path/to/captcha.png
```

## 4. What this site is (do not re-derive)

- **Jakarta Faces 14 + PrimeFaces**, server-rendered. No REST/JSON API.
- Pages are `/faces/<area>.xhtml`; the "same URL" often covers list → detail → editor, with state carried by POSTs.
- Every state change is a form POST carrying `jakarta.faces.ViewState` (rotates — always reuse the latest from the DOM).
- Ajax = same POST plus `jakarta.faces.partial.ajax=true`, `jakarta.faces.source=<id>`, `jakarta.faces.partial.execute=...`, `jakarta.faces.partial.render=...`; the response is a `<partial-response>` XML fragment.
- Fronted by an AWS ALB: keep `AWSALB`, `AWSALBCORS`, `AWSALBTG`, `AWSALBTGCORS` together with `JSESSIONID`.
- Auth is container FORM auth: `POST /j_security_check` with `j_username` / `j_password` (httpx-able, no captcha).

## 5. Known flows and component IDs

Full detail in `docs/`; quick reference:

| Area | Entry | Key IDs |
|---|---|---|
| Programming levels | `/faces/candidate/trackshome.xhtml` | — |
| Level tracks | `/faces/candidate/codeprogramgroup.xhtml?gt=CODETRACK&lev=N` | `pkglistform:cttbl:<row>:j_id_41` (category Show), `pkglistform:j_id_49:<row>:j_id_4h` (track Show) |
| Problem list | `/faces/candidate/codeprogram.xhtml` | form `pcform`, Solve `pctbl:<row>:j_id_5w` |
| Problem detail | same URL | `capval`, `proceedbtn`, captcha `img[src^="data:image/png"]` |
| Solver | same URL | `txtCode` (textarea), `ctracktxtCode` (Ace), `langs_input` (C=2, CPP23=9, Java=1, Python3=7), Save `j_id_bf`, Run `j_id_bg`, custom test `customtc_input`, `j_id_bt`/`j_id_bv`, result poll `j_id_9c`, progress `progresspanel` |
| Daily challenge | `/faces/candidate/dailychallenge.xhtml?k=DC` / `?k=DT` | gate only (600 solved required) — see `docs/03-daily-challenge.md` |
| Contests / tests | `/faces/candidate/testhome.xhtml?TT=ALL` | list/report mapped in `docs/04-contests-tests.md`; live test flow untested and **must not** be scheduled/started without user approval |

### Solver rules (hard-won)

- Run/Save call `cs()`, which compares the Ace editor (`txtCode` / `ace.edit('ctracktxtCode')`) with the hidden `#txtCode` textarea. If the editor is >30 chars longer, it **resets the editor from the textarea**.
- Therefore set **both** in one synchronous block, verify both, then click Run. Setting only one submits stale code.
- PrimeFaces polls (`snappoll`, `spoll`, etc.) can overwrite the editor with the server snapshot. Stop all poll widgets before editing: `for (const k in PrimeFaces.widgets) { try { PrimeFaces.widgets[k].stop?.(); } catch {} }`.
- Run is asynchronous: POST returns "Please wait…" and a 5s poll (`j_id_9c`). Poll `progresspanel` until it no longer says "Please wait".
- Result shapes: success (`Great! Your code has passed…` + `Proceed Next` `j_id_9i`), wrong answer (Input/Expected/Your output), compile error (compiler stderr), custom-test pass.
- WARNING: a successful real run marks the problem solved and it disappears from the list. Do not run solutions the user hasn't approved.
- In the KICKSTART track there is **no separate Submit** — Run evaluates.
- View Solution is client-side only (`showSolution()`), no request.

## 6. Daily challenge

Server-side gate, verified: both `k=DC` and `k=DT` return *"You must have solved at least 600 programs other than DC/DT … You have solved only 512"*. The HTML contains no challenge nodes (no editor, no `#txtCode`), so there is **nothing to bypass** — do not burn time on DOM tricks or URL guessing. The gate does not invalidate the session. Revisit only after the account crosses 600 solved.

## 7. Working loop for each area

1. Read the previous doc for conventions.
2. Open/navigate in the **existing** browser session. Do not restart it.
3. Probe with `eval` / `run-code`. Capture: URL, form ids, field names, payload shape, response shape, visible text, edge cases.
4. Confirm success **and** a failure path.
5. Write `docs/<NN>-<area>.md`:
   - status line (works / gated / blocked)
   - URLs and hierarchy
   - component IDs and exact POST payloads
   - result formats and gotchas
   - CLI implication
   - how it was verified (date, session)
6. Update the table in `docs/README.md`.
7. Report back and wait for confirmation before the next area.

Definition of done: reproducible from the doc alone, ~90–99% reliable, and no open questions that a single probe could answer.

## 8. Docs and repo conventions

```
docs/README.md              # index + status table + trace locations
docs/01-login.md            # login, session, profile, navigation map, CLI auth layer
docs/02-problems.md         # levels → sets → list → detail → solver
docs/03-daily-challenge.md  # gate, negative bypass proof
scripts/solve_captcha.py    # tesseract captcha solver
skillrack_cli/cli/          # CLI package: context, auth_cmds, account_cmds, problems_cmds,
                            #   problem_show_cmd, solver_cmds, crawl_cmds, parser,
                            #   problems_parser, solver_parser, main
skillrack_cli/session/      # httpx session package: forms, client (cookies), login, flow, profile
skillrack_cli/problems/     # read-only browsing: models, parsers_lists, parsers_detail, nav,
                            #   paging (datagrid pages), crawl (catalogue crawler), cache, api,
                            #   learn (Level 1 tutorials: chapters, lesson gate/summary)
skillrack_cli/partial.py    # PrimeFaces partial-response parsing (shared problems/solver)
skillrack_cli/solver/       # solver: captcha (OCR), editor/editor_parts (DOM discovery),
                            #   ajax (partial-response), payload (PF list/form rules),
                            #   entry (captcha->editor), api (toggle/save), run (run+poll)
skillrack_cli/htmlutil.py   # tiny stdlib DOM for card/button scraping
skillrack_cli/credentials.py# OS keyring wrapper
skillrack_cli/config.py     # ~/.config/skillrack paths + 0600 atomic writes
tests/                      # offline tests (mocked transport), split by concern:
                            #   test_login, test_login_hosts, test_profile_gate,
                            #   test_cookie_store, test_credentials,
                            #   test_problems_parsers, test_problems_nav, test_problems_cli
                            #   (+ support.py, fixtures_pages.py, fixtures_detail.py)
```

- File naming: `NN-kebab-case.md`, numbered in exploration order.
- **Keep files small (target ≤ ~150 lines).** One concern per file; when a
  file grows past ~150 lines, split it into a focused submodule (package
  with `__init__` re-exports) instead of appending. Applies to source and
  tests alike.
- Keep raw captures in `.playwright-cli/` (git-ignored) and cite them; never commit them.
- `.auth/`, `.playwright-cli/`, `traces/` are git-ignored. Keep it that way.
- When you learn a non-obvious rule (like the `open` vs `goto` trap), add it to this file **and** the relevant doc.

## 9. Tool cheatsheet

```sh
# inspect (no restart)
playwright-cli -s=skillrack eval "() => ({ url: location.href })"
playwright-cli -s=skillrack run-code "async page => { await page.goto(URL); return await page.evaluate(() => document.title); }"

# strip playwright-cli noise from output
... 2>&1 | sed -n '/### Result/,/### Ran/p'

# cookies (names only — never print values)
playwright-cli -s=skillrack cookie-list
```

**Do not run bare `cookie-list`** — current builds print full values (it leaked a live
`JSESSIONID` into a transcript once). If you need cookies, use `state-save <file>` and read the
file programmatically; never echo it.

## 10. Open questions / roadmap

- [x] Contests & Code/MCQ tests — lists/reports read-only; **live test flow unmapped** (do not schedule/start without approval)
- [x] Profile / stats / leaderboard / certificates — `docs/05-profile-stats.md`
- [x] Auth layer — `login`/`logout`/`whoami`/`status`/`profile show`, keyring + cookie cache, `docs/01-login.md`
- [x] Programs & courses crawl — mapped through Step 6, including two approved sequential Java tutorial runs
- [x] Confirm non-KICKSTART basic Code flow — Cognizant CTS C ProgramID 6695: Save/Run/Proceed Next verified; other specialized tracks/failure path remain untested
- [x] Map InfyTQ ProgramID 8854 editor (Python3 only in selector); Run semantics remain untested
- [x] Decide engine: httpx core + local captcha assist, Playwright only as fallback (decided 2026-12-13 from mapped JSF evidence)
- [x] Consolidate documented routes/actions into `docs/07-action-map.md`
- [x] Implement read-only problems browsing in `skillrack_cli` (`problems levels|categories|tracks|sets|list|show`, verified live; Level 1 = Learn page, no category group)
- [x] Implement solver entry (captcha submit → editor) + Save/Run via Ajax poll — multifib shape verified live on ProgramID 9862 (custom + real run, approved); free-editor Save/Run implemented from mapped payloads, live verification pending. A successful real Run marks the problem solved — still needs explicit approval per run
- [ ] Implement **View Solved** (`viewsolved.xhtml`, linked from Programming home `trackshome.xhtml`) — read-only solved counts per track/tutorial/test (`solcnt` selector `tr|co|te`, mapped in `docs/06`). **Never** click “Check Pending Programs” without explicit approval (state-changing: enables pending programs)
