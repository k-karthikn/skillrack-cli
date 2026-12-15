# HANDOFF — resume here in a fresh chat

Read `AGENTS.md` (rules/map) first. This file = current state only.
Updated: 2026-12-15 (cross-platform hardening on `feat/cross-platform`; merge waits for approval).

## Where we are

| Step | Area | Status | Doc |
|---|---|---|---|
| 1 | Login + session | works | `01-login.md` |
| 2 | Problems → solver → Run/Save | works; multifib + free-code both live-verified incl. approved real runs (9862, 7866) | `02-problems.md` |
| 3 | Daily Challenge | gated (600 solved), no bypass | `03-daily-challenge.md` |
| 4 | Contests/tests | read-only mapped; out of scope to implement (AGENTS rule 7) | `04-contests-tests.md` |
| 5 | Profile/stats/leaderboards | mapped read-only; claim/analyse unexecuted | `05-profile-stats.md` |
| 6 | Programs/courses + View Solved | mapped; tutorial runs done in browser | `06-programs-courses.md` |
| 7 | Endpoint/action map | consolidated | `07-action-map.md` |
| 9 | Cross-platform hardening | implemented + offline-tested on Linux; device checklist pending; **unmerged branch** | `09-platforms.md` |

## Immediate next action

Cross-platform branch (`feat/cross-platform` in worktree
`../skillrack-cli-xplat`) is implemented, tested, and documented; **wait for
explicit user approval before merging**. Next after merge: real-device
manual checklist in `docs/09-platforms.md` (Windows/Android/macOS);
Daily Challenge when account qualifies (600 solved). Full uncapped crawl
verified 2026-12-14 (exit 0, 518 problems / 58 sets, 0 dupes). Details in
`02-problems.md`.

## Browser state (last known)

Session `-s=skillrack` (headed, persistent) last used 2026-12-13 capturing
PF Run/poll on the 9862 editor (custom passed in-browser), authenticated.
Do not assume still open. Protocol: `browser-protocol.md`. Idle timeout ≈82 min.

## Hard constraints

- No test/contest scheduling or joining; no certificate claims; no
  “Check Pending Programs” (`viewsolved.xhtml`) — all state-changing.
- Real (non-custom) runs mark problems solved: explicit approval per run.
- Out of scope: AGENTS.md rule 7 list (Code/MCQ, Prime, paid events, LACS,
  Telegram, buy plans, CTC, articles, Help).
- One area at a time; no passwords/cookie values in chat/docs/commits.

## Repo state

Python ≥3.11, uv, `skillrack_cli:main`; core deps httpx/inquirerpy/keyring/rich;
optional extras `ocr` (Pillow) + `watch` (Playwright). 137 offline tests pass
(core-only: 132 pass + 5 Pillow-dependent skipped); every `.py` ≤150 lines.
Cross-platform work is on `feat/cross-platform` awaiting merge approval.
User manual-test record: `manual_test.md` (untracked, user's file).
Site model: `site-model.md`.
