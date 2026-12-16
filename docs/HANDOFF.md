# HANDOFF — resume here in a fresh chat

Read `AGENTS.md` (rules/map) first. This file = current state only.
Updated: 2026-12-16 (code-quality pass: dead code/shims removed, CLI + mirror helpers deduped,
watch/stats JSF ids centralized; CTS “missing 34” diagnosed as already-solved;
Phase A datatable helper + Phase B/C/D medals (skillrack/medals, `medals` CLI,
interactive Team Medals entry, tests).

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
| 9 | Cross-platform hardening | merged `master` @ `55bd046`; real-device checklist pending | `09-platforms.md` |

## Immediate next action

CTS “34 missing problems” is **not a bug**: the account already solved 34 of
the 35 CTS programs, and solved problems are removed from the list — only
`6696` remains unsolved (`viewsolved` 34 + list 1 = title 35; same arithmetic
verified on KICKSTART SET001/002/003 and Recursion). Details + table in
`06-programs-courses.md` (“Solved programs are removed from the list”).
**Decided 2026-12-15 (user): leave them.** Solved problems are not reopenable
in this site's list flow (no per-program route by id; `viewsolved` is counts
only; title click is a no-op; fabricated row buttons are ignored), so the 34
stay documented-only — not part of the harvest. Harvest scope therefore closes
at 514 L2–L6 programs + 379 L1 units (893 total). `6696` stays unsolved and is
the only listed CTS card; submitting it would be a separate, approved task.

## Browser state (last known)

Session `-s=skillrack` (headed, persistent) opened and authenticated
2026-12-15; left parked on the CTS problem list (`codeprogram.xhtml`, Id-6696
card). Verified `viewsolved` in-browser (`123 Programs Solved`, CTS 34).
Do not assume still open. Protocol: `browser-protocol.md`. Idle timeout ≈82 min.

## Hard constraints

- No test/contest scheduling or joining; no certificate claims; no
  “Check Pending Programs” (`viewsolved.xhtml`) — all state-changing.
- Real (non-custom) runs mark problems solved: explicit approval per run.
- Out of scope: AGENTS.md rule 7 list (Code/MCQ, Prime, paid events, LACS,
  Telegram, buy plans, CTC, articles, Help).
- One area at a time; no passwords/cookie values in chat/docs/commits.

## Repo state

Python ≥3.11, uv, `skillrack:main`; core deps
httpx/inquirerpy/keyring/pillow/rich; optional extra `watch` (Playwright).
265 offline tests pass; modules stay near the 150-line guideline. Captcha uses an exact bitmap
decoder (`solver/captcha_bitmap.py`, Pillow core): 120/120 on saved native
corpus, manual saved-PNG fallback remains; Tesseract OCR/preprocess path
removed. Cross-platform merged at `55bd046`. Package roots are now concern
subpackages (`credentials/`, `stats/`, `leaderboards/`, `watch/`); flat
modules left: `config`, `htmlutil`, `partial`, `site`, `site_mirror`.
User manual-test record: `docs/10-manual-tests.md`.
Harvest task prompt: `docs/harvest-prompt.md`.
Site model: `site-model.md`.
