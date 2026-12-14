# HANDOFF — resume here in a fresh chat

Read `AGENTS.md` first (working agreement + hard-won rules). This file is only the current state.

Updated: 2026-12-13, after solver (multifib live-verified), pagination and catalogue crawler; grouped commits made, user manual-testing next.

## Where we are

| Step | Area | Status | Doc |
|---|---|---|---|
| 1 | Login + session | works | `docs/01-login.md` |
| 2 | Problems → solver → Run/Save | works (captcha-gated entry) | `docs/02-problems.md` |
| 3 | Daily Challenge (DC/DT) | gated 512/600, no bypass | `docs/03-daily-challenge.md` |
| 4 | Contests / Code-MCQ tests | lists + past reports mapped; **live test flow unmapped** | `docs/04-contests-tests.md` |
| 5 | Profile / stats / leaderboards / certificates | mapped read-only; claim/analyse-now unexecuted | `docs/05-profile-stats.md` |
| 6 | Programs / courses crawl | mapped; two approved tutorial solutions executed | `docs/06-programs-courses.md` |
| 7 | Endpoint / action map | consolidated from mapped docs; gaps remain explicit | `docs/07-action-map.md` |

`docs/README.md` holds the same table + trace locations.

## Immediate next action

- Step 6 follow-ups are complete: Java H001 and two sequential tutorial programs (ProgramIDs 1624 and 1625) passed with explicit user approval. See `docs/06-programs-courses.md` and `.playwright-cli/2026-12-13-java-tutorial-two-cycles.json`.
- The first non-KICKSTART C CTS success flow is mapped: ProgramID 6695 Save/Run passed; `j_id_9i` returned to the challenge list and removed 6695. Other specialized tracks and this sample’s failure path remain untested. See `docs/02-problems.md` and `.playwright-cli/2026-12-13-cognizant-6695-result.json`.
- InfyTQ SET 001 ProgramID 8854 (“Pronic Integers in N”) editor is mapped after CAPTCHA; its selector offers only Python3 (`langs_input=7`), although the track card lists Java and Python. No code was entered, saved, or run. Captures: `.playwright-cli/2026-12-13-infyTQ-8854-detail-gate.json` and `.playwright-cli/2026-12-13-infyTQ-8854-editor.json`.
- The route/action index is consolidated in `docs/07-action-map.md`. **Engine decided: httpx core** (Playwright = mapping/fallback). Read-only problem browsing is implemented and verified live end-to-end (`problems levels|categories|tracks|sets|list|show`, captcha-out on detail); Level 1 is the Learn page and raises a clear error for category commands. See `docs/02-problems.md#cli-read-only-browsing-implemented-httpx`.
- Solver entry + Save/Run implemented (`skillrack_cli/solver/`, `problems solve`): captcha OCR (with 400%-upscale retry) → editor (free `txtCode` shape or multifib fill-blanks shape, discovered from DOM) → Ajax Run + `j_id_9c` poll. **Multifib verified live on ProgramID 9862** (custom test passed; approved real run passed, 9862 left the list). Key payload rules in `docs/02-problems.md` (space-joined PF execute/render, whole-form serialization). Free-editor Save/Run implemented from mapped payloads but **not yet live-verified**; InfyTQ Save/Run/failure and live tests remain unmapped — do not infer those contracts. A successful real Run marks the problem solved: still get explicit approval per run.
- **Pagination + crawler added** (patterns adapted from eiga-cli): problem lists aggregate all datagrid pages (`<id>_pagination/_skipChildren/_first/_rows` posts; detail/editor resolution searches across pages — verified live on KICKSTART SET001, 39 problems, page-4 detail 7904). `problems crawl` dumps the catalogue to JSON (dedupe, caps, partial-failure reporting, 15-min complete-crawl cache) — verified live with `--max-problems 60` on Level 2.
- **Level 1 (tutorials) browsing added**: `--level 1` categories/tracks via `gt=CODETUTOR`, `sets` = course chapters, `list`/`show` = lesson gate/summary (verified live: C/Java categories, C-H001 summary lesson, Java ProgramID 1626 gate). Tutor *solving* not wired yet (`solve --level 1` cleanly errors).
- **Next to implement — View Solved**: `viewsolved.xhtml` (Programming home → “View Solved”) read-only solved counts via `solcnt` selector (`tr` tracks / `co` tutorials / `te` tests), mapped in `docs/06-programs-courses.md`. ⚠️ “Check Pending Programs” is state-changing — never click without explicit approval.

## Browser state (last known)

- Used session `-s=skillrack` (headed, persistent profile); last used 2026-12-13 to capture real PrimeFaces Run/poll requests on the ProgramID 9862 multifib editor (custom test passed in-browser). Authenticated at last check. Do not assume it remains open.
- Login/profile lives in `~/.cache/ms-playwright/daemon/<hash>/ud-skillrack-chromium`. Reopen with `--headed --persistent` if needed, then `goto` only (never `open <url>` while running). If redirected to a login 404 after submit, `goto` profile and verify `Logout`. See `docs/01-login.md`.
- Server idle timeout observed ≈82 min can invalidate `JSESSIONID`.

## Hard constraints (do not violate)

- Do **not** schedule, start, or submit any test/contest (LACS `dailywebinar.xhtml` Schedule / `codeprogramsingle.xhtml` Join untouched).
- Do **not** run solutions that mark problems solved without explicit approval.
- Do **not** click **“Check & Claim”** certificates or trigger state-changing course/certificate actions without approval.
- **“Check Pending Programs” (`viewsolved.xhtml`) is state-changing** (enabled pending items on `KICKSTART SET001` in an earlier probe). Do not automate without approval.
- One area at a time; ~90–99% verified before advancing. No passwords/cookie values in chat, docs, or commits.
- **Out of scope (user decision 2026-12-13, AGENTS.md rule 7):** do not test/analyze/implement Code/MCQ implementations, Prime content, paid events, live assisted coding sessions (LACS), the Telegram group, buy plans, the CTC indicator, articles, or Help — including the homepage Telegram-join and YouTube-XOR cards quoted there.

## Repo state

- Python project `skillrack-cli`, uv, entry `skillrack_cli:main`. Auth layer verified live 2026-12-13 (`login/logout/whoami/status/profile show`, keyring + `~/.config/skillrack/cookies.json` 0600). Read-only `problems` browsing (`skillrack_cli/problems/` package) verified live the same day; solver (`skillrack_cli/solver/`) verified live on 9862. Offline suite now 54 tests across split `tests/test_*.py` files, all passing. Codebase reorganized into packages (`session/`, `problems/`, `solver/`, `cli/`) with every file ≤ ~150 lines — keep it that way (see AGENTS.md §8). `login --debug` available.
- **Grouped commits made 2026-12-13** (scaffold / docs / core / session / problems / solver / cli / tests — see `git log`). `.gitignore` covers `.auth/`, `.playwright-cli/`, `traces/`, `dumps/`, `logs/`. Key files: `AGENTS.md`, `docs/0*.md`, `scripts/solve_captcha.py`, `skillrack_cli/*`, `tests/*`.
- `dumps/skillrack.html` stale. Step 6 details in `docs/06-programs-courses.md`.

## Site model in one line

Jakarta Faces + PrimeFaces, server-rendered, `/faces/*.xhtml`, state in form POSTs with rotating `jakarta.faces.ViewState`, Ajax = partial-response XML; ALB sticky cookies + `JSESSIONID`; container FORM auth at `POST https://skillrack.com/j_security_check` (no captcha).
