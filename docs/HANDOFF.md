# HANDOFF — resume here in a fresh chat

Read `AGENTS.md` (rules/map) first. This file = current state only.
Updated: 2026-12-25 (network-level verification live-probed read-only —
Cloudflare edge, HTTP/1.1-only, 303 login, query-dropping POSTs; see
`14-network-verification.md`. Browser `-s=skillrack` left open + logged in.)
Earlier 2026-12-22: profile `change-password` form mapped from the unlocked
manageprofile page + implemented as `profile change-password`; offline tests
only — live submit not executed). Earlier 2026-12-21: Daily DC/DT recent
ranking tab mapped + implemented. Earlier 2026-12-20: Daily Challenge/Test
mapped + implemented. Earlier 2026-12-16: code-quality pass, medals CLI.

## Where we are

| Step | Area | Status | Doc |
|---|---|---|---|
| 1 | Login + session | works | `01-login.md` |
| 2 | Problems → solver → Run/Save | works; multifib + free-code both live-verified incl. approved real runs (9862, 7866) | `02-problems.md` |
| 3 | Daily Challenge/Test (DC/DT) | works; `daily show\|open\|solve`, httpx only (blur watcher `mp1`), gate/completed states handled; DC 8400 + DT 8482 real runs passed 2026-12-20 | `03-daily-challenge.md` |
| 4 | Contests/tests | Code/MCQ scope lifted 2026-12-25; scheduled code test mapped + completed live 2/2 (Run=submit, captcha/Ace/`cs()` guard mapped); code-test CLI MVP implemented (`codetest list\|solve`, `skillrack/codetests/`, offline-tested, `list` live-verified; full live run pending a scheduled code test + approval); MCQ catalogue captured (205 tests) and MCQ scheduled+taken end-to-end mapped (2 tests: 100%, 90%), CLI pending | `04-contests-tests.md` |
| 5 | Profile/stats/leaderboards | mapped read-only; claim/analyse unexecuted; code/MCQ + daily DC/DT all-time & recent (Past 7*24h) leaderboards implemented; code report list now carries per-test summary (points); `profile change-password` implemented (form/ids live-probed, submit offline-tested; live password change not run) | `05-profile-stats.md` |
| 6 | Programs/courses + View Solved | mapped; tutorial runs done in browser | `06-programs-courses.md` |
| 7 | Endpoint/action map | consolidated | `07-action-map.md` |
| 9 | Cross-platform hardening | merged `master` @ `55bd046`; real-device checklist pending | `09-platforms.md` |

## Immediate next action

Profile `change-password` is mapped and implemented (2026-12-22): unlocked
manageprofile form `j_id_3u`/`j_id_3u:msg` parsed live, PrimeFaces Ajax submit
mocked in tests, stored password updated after success. Live submit is
state-changing and NOT run — ask the user before testing it on the real account.
Daily Challenge/Test remains done/live-verified (2026-12-20).

Scheduled code-test CLI MVP is implemented (2026-12-25):
`codetest list` (read-only, live-verified on logged-in cookies) and
`codetest solve --yes` (Take → Start → captcha → Save → Run →
Proceed Next; caller-supplied ProgramID solutions via `--solutions-file`
(no built-in solutions in the library since the 2026-12-30 generic
refactor; example: `user_scripts/codetest_solutions_1434.py`); rejects
MCQ/RESUME pages; never sends `mp1`).
363 offline tests pass; ruff/vulture clean. **Live httpx run verified
2026-12-25** on a user-provided account with explicit approval
(`ref=15070218`, same `Id=29832` template): 2/2 passed on the first
attempt via `codetest solve --ref 15070218 --yes`; `codetest list`
subsequently showed 0 scheduled tests. Exact raw POST captures and
failure/other-template shapes remain unprobed. MCQ catalogue is
fully captured (205 tests) and two MCQ tests were scheduled+taken
end-to-end (CHAIN RULE - 001 100%, PARA JUMBLES-FL-001 90%; end
blocked until 30-40% time consumed); MCQ CLI pending; MCQ
report-detail "View" page remains unclicked.
Other candidates if
the user prefers: optional interactive-mode Daily menu, remaining
`ROADMAP.md` items (InfyTQ untested paths need approval). User's
uncommitted `crawl_walk.py` / `user_scripts/*` edits are theirs —
untouched.

## Browser state (last known)

Session `-s=skillrack` opened headed+persistent 2026-12-25, launched on
`about:blank` with context-level init scripts registered before any
SkillRack navigation (anti-close + copy/paste bypass; procedure and
script in `browser-protocol.md`). User switched accounts manually in
the visible browser; code-test run completed on the last account and
the browser was left open on the completion page (`codetest.xhtml`,
“You have successfully completed the test.”). Server idle timeout
≈82 min observed previously — re-check `loggedIn` before assuming.
Daily pages still never mirrored (httpx-only, `mp1` watcher); code-test
pages likewise carry `mp`/`mp1` OnBlur submits — never click/send them.

## Hard constraints

- Test/contest **scheduling** and joining an already-scheduled test are
  allowed only with explicit user approval per run (lifted 2026-12-25).
  No certificate claims; no “Check Pending Programs” (`viewsolved.xhtml`)
  — all state-changing.
- Real (non-custom) runs mark problems/daily attempts solved: explicit approval per run.
- Daily page blur/fullscreen watcher: CLI is httpx-only, never sends `mp1` or mirrors it in `--watch`.
- Out of scope: AGENTS.md rule 7 list (Code/MCQ, Prime, paid events, LACS,
  Telegram, buy plans, CTC, articles, Help).
- One area at a time; no passwords/cookie values in chat/docs/commits.
- Password changes are state-changing: live submit needs explicit user approval.

## Repo state

Python ≥3.11, uv, `skillrack:main`; core deps
httpx/inquirerpy/keyring/pillow/rich; optional extra `watch` (Playwright).
350 offline tests pass; profile change-password lives in
`session/password_form.py` + `session/password.py`, CLI
`cli/password_cmds.py` + `cli/profile_parser.py`, with
`credentials.update_password`; new `leaderboards/recent.py` for daily recent-tab
activation; modules stay near the 150-line guideline. New package
`skillrack/daily/` + `cli/daily_parser.py`/`daily_cmds.py`; solver now uses
`Editor.code_field` (generated textarea names work). Captcha uses an exact bitmap
decoder (`solver/captcha_bitmap.py`, Pillow core): 120/120 on saved native
corpus, manual saved-PNG fallback remains; Tesseract OCR/preprocess path
removed. Cross-platform merged at `55bd046`. Package roots are now concern
subpackages (`credentials/`, `stats/`, `leaderboards/`, `watch/`); flat
modules left: `config`, `htmlutil`, `partial`, `site`, `site_mirror`.
User manual-test record: `docs/10-manual-tests.md`.
Harvest task prompt: `docs/harvest-prompt.md`.
Site model: `site-model.md`.
