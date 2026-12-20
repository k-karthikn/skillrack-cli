# Roadmap (moved from AGENTS.md §10, 2026-12-13)

Engine: **httpx core** + exact bitmap captcha decoder (Pillow); Playwright =
mapping/fallback only.

## Done

- [x] Auth layer (`login/logout/whoami/status/profile show`) — `docs/01-login.md`
- [x] Problems browsing + pagination + crawl — `docs/02-problems.md`
- [x] Solver: captcha→editor, Save/Run+poll; multifib live-verified (9862 custom+real), free-code live-verified (7866 custom CLI+browser, approved real run passed) — `docs/02-problems.md`
- [x] Level 1 tutorial browsing (categories/courses/chapters/lesson) — `docs/06-programs-courses.md`
- [x] Programs/courses mapped incl. approved Java tutorial runs (browser) — `docs/06`
- [x] Non-KICKSTART C flow verified in browser (CTS 6695 Save/Run) — `docs/02`
- [x] InfyTQ 8854 editor mapped (Python3-only selector) — `docs/02`
- [x] Profile/stats/leaderboards/certificates mapped read-only — `docs/05`
- [x] Contests lists/reports mapped read-only — `docs/04`
- [x] Endpoint/action map consolidated — `docs/07-action-map.md`
- [x] Level 100 (Prime) removed from CLI (manual-test plan) — `docs/10-manual-tests.md`
- [x] Full uncapped crawl verified: exit 0, 518 problems / 58 sets, 0 dupes, no empty sets (2026-12-14)
- [x] **Deterministic bitmap captcha decoder** (120/120 saved native corpus; manual saved-PNG fallback); old Tesseract OCR path removed — `docs/02-problems.md`
- [x] **Daily Challenge/Test** (`daily show|open|solve --kind DC|DT`; lib `site.daily/open_daily/solve_daily`): map page states (gate/completed/challenge), captcha gate, generated code textarea name, Save/Run/real runs; httpx-only because the page watches blur (`mp1`) and fullscreen — `docs/03-daily-challenge.md`

## Next to implement

- [x] **View Solved** (`problems solved --type tracks|tutorials|tests`):
  read-only counts verified live (121 tracks / 361 tutorials / 38 tests);
  Check Pending buttons never posted.
- [ ] Further free-code real runs as desired (needs per-run approval).
- [x] **Tutor solving** for Level 1 — live-verified real runs on 1626/1627/1628 (chapter advanced to 1629).
- [x] **Editor View Solution extraction** (`problems solution [--lang]`, lib `site.solution()`/`solver.view_solution()`, interactive "view first" step) — per-language solutions from `#solndiv`, live-verified on 7870.
- [x] **Solution-harvest helpers**: `problems units` (completed-chapter unit
  solutions) + `problems editor` (read-only editor info) — live-verified.
- [x] **Profile output cleanup**: `profile show` prints parsed fields only;
  fetch (`session.load_profile`) and rendering (`ui.print_profile_text`) shared
  with interactive Profile + lib facade (styled on TTY, plain when piped)
  (`--raw` keeps the full dump), merged with public resume stats +
  certificates from the profile View link — `docs/10-manual-tests.md` §2 resolved.
- [x] Leaderboards CLI (`leaderboards --type code|mcq [--page N|--all]`) —
  live-verified; scheduling/joining stays out of scope (rule 7).
- [x] Stats/reports CLI (`stats mcq|code|score|time`) — live-verified
  read-only; Analyse Now never invoked.
- [x] Contests read-only views covered by `stats mcq/code` (lists +
  summaries). Live participation stays out of scope per AGENTS.md rule 7.
- [x] **Interactive mode**: bare `skillrack-cli` (TTY) opens an InquirerPy
  home menu (Programming/View Solved/Leaderboards/Stats/Profile) drilling
  to the problem statement, with optional `--solution`/`--blanks` presets
  and confirm-before-real-run. Fuzzy-search menus everywhere; leaf lists
  are searchable option lists (all pages fetched); Rich colors/spinners
  for raw prints (statement/profile/results), Press-Enter pauses.
  Non-TTY bare invocation prints help.
- [x] **Library facade** (`Skillrack` in `site.py` + `examples/automation_loop.py`):
  one client for automation loops over ready-made solution files;
  live-verified (custom solve via facade). Merged to master — see
  `docs/ARCHITECTURE.md` for the layering contract.
- [x] **Watch mirror** (`--watch` on show/solve/solution + library
  `watch_session`): headed browser replays navigation post-hoc (own
  login session; mirroring *during* httpx ops corrupts ViewState — live
  finding), screenshots per step. Hardened: GET retry/backoff, EOF-safe
  prompts, watch failures never fail commands. (Merged to master.)
- [x] **Cross-platform hardening** (`feat/cross-platform`, unmerged pending
  approval): Python ≥3.11 + optional extra (`watch`); platform
  config dirs; keyring-with-file-fallback credential store
  (`SKILLRACK_CREDENTIAL_STORE`, `SKILLRACK_PASSWORD`); non-fatal captcha
  fallback (save PNG, `--captcha-dir`, prompt, `CaptchaChallenge`/
  `CaptchaRequired`, missing Pillow degrades cleanly); Windows
  stdio UTF-8 + replace retries; Windows/macOS browser discovery and
  Android/Termux watch graceful no-op. See `docs/09-platforms.md`.

## Blocked / later

- InfyTQ Save/Run + failure paths: untested; needs approval before real runs.
