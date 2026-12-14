# Roadmap (moved from AGENTS.md §10, 2026-12-13)

Engine: **httpx core** + local captcha OCR; Playwright = mapping/fallback only.

## Done

- [x] Auth layer (`login/logout/whoami/status/profile show`) — `docs/01-login.md`
- [x] Problems browsing + pagination + crawl — `docs/02-problems.md`
- [x] Solver: captcha→editor, Save/Run+poll; multifib live-verified (9862) — `docs/02-problems.md`
- [x] Level 1 tutorial browsing (categories/courses/chapters/lesson) — `docs/06-programs-courses.md`
- [x] Programs/courses mapped incl. approved Java tutorial runs (browser) — `docs/06`
- [x] Non-KICKSTART C flow verified in browser (CTS 6695 Save/Run) — `docs/02`
- [x] InfyTQ 8854 editor mapped (Python3-only selector) — `docs/02`
- [x] Profile/stats/leaderboards/certificates mapped read-only — `docs/05`
- [x] Contests lists/reports mapped read-only — `docs/04`
- [x] Endpoint/action map consolidated — `docs/07-action-map.md`
- [x] Level 100 (Prime) removed from CLI (manual-test plan) — `manual_test.md`

## Next to implement

- [ ] **View Solved** (`viewsolved.xhtml` from `trackshome.xhtml`): read-only
  counts via `solcnt` (`tr|co|te`), mapped in `docs/06`. ⚠️ Never click
  “Check Pending Programs” without approval (state-changing).
- [ ] Live-verify **free-code solver** Save/Run (custom test first; real run
  needs per-run approval).
- [ ] **Tutor solving** for Level 1 (gate → tutor editor Save/Run).
- [ ] **Profile output cleanup**: `profile show` currently dumps the whole
  page; store/print only needed fields (`manual_test.md` §2 note).
- [ ] Stats/leaderboards/reports CLI (read-only; reuse pagination patterns).
- [ ] Contests read-only CLI (lists + past reports). Live participation
  stays unmapped/out-of-scope per AGENTS.md rule 7.

## Blocked / later

- Daily Challenge: server gate at 600 solved; revisit when account qualifies.
- InfyTQ Save/Run + failure paths: untested; needs approval before real runs.
- Full uncapped crawl verification run.
