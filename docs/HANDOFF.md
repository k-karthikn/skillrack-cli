# HANDOFF — resume here in a fresh chat

Read `AGENTS.md` (rules/map) first. This file = current state only.
Updated: 2026-12-13 (manual testing complete; Level 100 removed; docs reorganized).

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

## Immediate next action

See `ROADMAP.md` for the full list. Top items: profile-output cleanup is
done; remaining = optional `--watch`, Daily Challenge when account
qualifies. (Leaderboards/stats/View Solved/tutor solving all done.)
Pagination/crawler/Level-1 browsing done and live-verified; **full uncapped
crawl verified 2026-12-14 (exit 0, 518 problems / 58 sets, 0 dupes)**;
free-code custom verified (CLI + browser, 7866). Details in `02-problems.md`.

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

Python ≥3.13, uv, `skillrack_cli:main`; 84 offline tests passing; every
`.py` ≤150 lines. Grouped commits in `git log` (latest: docs reorganization).
User manual-test record: `manual_test.md` (untracked, user's file).
Site model: `site-model.md`.
