# SkillRack CLI — exploration notes

Evidence captured with Playwright (`playwright-cli -s=skillrack --headed --persistent`) against https://skillrack.com. These notes are the proof/reference for building the CLI.

**Resuming in a new chat?** Read `AGENTS.md` (compact map) then [HANDOFF.md](HANDOFF.md) (state), then only the one area doc you need. Cross-cutting: [browser-protocol.md](browser-protocol.md), [site-model.md](site-model.md), [ROADMAP.md](ROADMAP.md).

## Docs

| Step | File | Status |
|---|---|---|
| 1. Login + session | [01-login.md](01-login.md) | mapped (works) |
| 2. Problems / practice (list → detail → solver) | [02-problems.md](02-problems.md) | browsing + pagination + crawl + solver implemented (httpx); multifib solver verified live (9862 custom+real); free-editor solver implemented, live verification pending; InfyTQ editor mapped, Run untested |
| 3. Code run/submit/results | covered inside [02-problems.md](02-problems.md#solver-editor--run) | mapped (Run = evaluate; no separate Submit in this track) |
| 4. Daily challenge/test | [03-daily-challenge.md](03-daily-challenge.md) | mapped + implemented (`daily show\|open\|solve`, httpx only; DC/DT live-verified 2026-12-20; one-shot per day; blur watcher never sent) |
| 5. Contests/tests | [04-contests-tests.md](04-contests-tests.md) | live code test mapped+completed (2/2) and MCQ scheduled+taken end-to-end mapped (2026-12-25); MCQ catalogue 205 tests; code-test CLI MVP implemented (`codetest list\|solve`, live full run pending); MCQ CLI pending |
| 6. Profile/stats/leaderboard/certificates | [05-profile-stats.md](05-profile-stats.md) | mapped (read-only; print/cert-claim unexecuted); code/MCQ + daily DC/DT leaderboards implemented |
| 7. Programs/courses (full crawl) | [06-programs-courses.md](06-programs-courses.md) | mapped; marker audit and three approved Java tutorial runs complete; two sequential `Proceed Next` cycles verified |
| 8. Endpoint/action map | [07-action-map.md](07-action-map.md) | consolidated documented routes and actions; live gaps remain explicit |
| 9. Answer/editor formats | [08-answer-formats.md](08-answer-formats.md) | surveyed 6 free-code contracts + multifib; read-only, nothing solved |
| 9. Platform support | [09-platforms.md](09-platforms.md) | cross-platform matrix, credential-file fallback, non-fatal captcha fallback, watch platform rules, device checklist |
| 10. Manual test record | [10-manual-tests.md](10-manual-tests.md) | per-level end-to-end command checklist (how the CLI was verified by hand) |
| 11. Releasing | [11-releasing.md](11-releasing.md) | tag → tests → build → PyPI (Trusted Publishing); PyPI-only (no GitHub Release/binaries) |
| 12. Binary install/update | [12-binary-install-update.md](12-binary-install-update.md) | One-line installers + release zips (historical design notes at end) |
| 13. Code quality | [13-code-quality.md](13-code-quality.md) | audit rules: dead code, dedupe, constants, error logging, style, verification |
| 14. Network verification | [14-network-verification.md](14-network-verification.md) | live transport evidence (2026-12-25): Cloudflare edge, HTTP/1.1-only ALPN, cookie set, 303 login, query-dropping POSTs, Ajax paging, missing security headers, mixed-content logo |
| — | [harvest-prompt.md](harvest-prompt.md) | reusable task brief for harvesting Level-N programs into the solutions repo |
| — | [audit/](audit/README.md) | read-only architecture/logic audit (2026-12-17): 2 high, 4 medium, 14 low; 267 tests pass |
| — | [browser-protocol.md](browser-protocol.md) · [site-model.md](site-model.md) · [ROADMAP.md](ROADMAP.md) | browser session rules · JSF/PF model + solver rules · done/next/blocked list |

## Raw traces (local, git-ignored)

- `.playwright-cli/` — playwright-cli snapshots/logs/network traces for session `skillrack`.
- `.auth/auth.json` — saved Playwright storage state (cookies + localStorage). **Do not commit.**
- Live session profile (the actual auth store): `~/.cache/ms-playwright/daemon/<hash>/ud-skillrack-chromium`. Reopen with `--headed --persistent`; navigate with `goto`, **not** `open <url>` (that restarts headless with a temp profile and logs you out). See [01-login.md](01-login.md#where-the-session-actually-lives-learned-the-hard-way).

## CLI (auth + problems browsing/pagination/crawl/solver implemented)

`skillrack-cli login | logout | whoami | status | profile show`
`skillrack-cli problems levels|categories|tracks|sets|list|show|solve|solution|editor|crawl|solved|units`
`skillrack-cli leaderboards --type code|mcq|dailychallenge|dailytest [--ranking all|recent]`
`skillrack-cli daily show|open|solve [--kind DC|DT]` (httpx only; never mirrored)

Credentials: OS keyring (service `skillrack-cli`) when usable, else private 0600
`credentials.json` fallback in the platform config dir; session cookies in the same
dir (`cookies.json`, 0600). Env: `SKILLRACK_CREDENTIAL_STORE=auto|keyring|file`,
`SKILLRACK_PASSWORD` (read-only override), `SKILLRACK_CONFIG_DIR`,
`SKILLRACK_CAPTCHA_DIR`. Captcha decode failure saves the PNG and prompts (or raises
`CaptchaRequired`); see [09-platforms.md](09-platforms.md). No password ever goes
through argv or shell history — `login` prompts hidden, or reads `--password-stdin`.
`logout` deletes both stores + cookies. See [01-login.md](01-login.md#cli-auth-layer-implemented).

Tests: `uv run python -m unittest discover -s tests` (offline, mocked transport).

## User scripts (library, not CLI)

`user_scripts/` holds small automations built on the `skillrack` facade —
currently `solve_easy_level2.py`: pick the most-solved-unsolved problems of a
level, run each with a headed-browser replay, payloads from
`--solutions-dir/<pid>.c|.blanks`. `--plan` is read-only; a real Run marks
problems solved. See `user_scripts/README.md`.

## Conventions

- Authenticated pages are JSF/PrimeFaces (`.xhtml`), server-rendered. State changes are POSTs carrying `jakarta.faces.ViewState` + component ids (and `jakarta.faces.partial.ajax=true` for Ajax updates).
- Canonical page form: `/faces/<area>.xhtml`.
- Observed on: 2026-12-13, Linux, Playwright CLI v0.1.1 (playwright-cli wrapper), Chromium persistent profile.
