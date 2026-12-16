# AGENTS.md — skillrack-cli (compact map; detail lives in docs/)

CLI for skillrack.com (`skillrack:main`, Python ≥3.11, uv). **Map first,
code second:** explore live in a browser, record evidence in `docs/`, then
implement. Engine (decided): **httpx core** + deterministic local bitmap
captcha decoder (Pillow); Playwright optional for mapping/watch fallback.

## Read order (token-saving for agents)

1. `docs/HANDOFF.md` — current state + next action only (~45 lines).
2. This file — rules + map.
3. **One** area doc for the task at hand (table below). Do not read all docs.
   Cross-cutting detail: `docs/browser-protocol.md`, `docs/site-model.md`.

## Golden rules

1. One step at a time; ~90–99% verified before advancing.
2. Visible browser always (user watches); never hide/close it silently.
3. Evidence over assumption — every `docs/` claim from a live probe.
4. No secrets in repo/chat/commits (passwords, cookie values).
5. Ask before destructive/irreversible actions (closing browser, submitting
   a solution that marks it solved, changing account state).
6. Small honest docs; include payloads/ids needed to redo the work.
7. **Out of scope — do not test/analyze/implement** (user, 2026-12-13):
   Code/MCQ implementations, Prime content, paid events, live assisted
   coding sessions (LACS), Telegram group, buy plans, CTC indicator,
   articles, Help — incl. homepage `profile.xhtml` cards: “PLEASE JOIN New
   SkillRack Telegram Group … solve the CAPTCHA challenge by Rose …
   https://telegram.me/joinchat/e1fAGsrU76I2YmVl” and “SkillRack YouTube -
   Swap using XOR … https://youtu.be/TtVvGrth6h0”.
8. **Don't dump everything in AGENTS.md.** This file = rules + pointers only.
   Detail goes to `docs/<area>.md` (or browser-protocol/site-model/ROADMAP);
   a new non-obvious rule gets one line here + the detail in its doc.

## Browser (summary — full protocol: docs/browser-protocol.md)

- Session `-s=skillrack`, persistent profile in
  `~/.cache/ms-playwright/daemon/<hash>/ud-skillrack-chromium`.
- Open once headed+persistent; navigate **only** with `goto` — never
  `open <url>` again (headless temp profile = silent logout).
- Check before assuming: `eval "() => ({url:location.href, loggedIn:…Logout…})"`.
- Never bare `cookie-list` (prints values); use `state-save` + read file.

## Site model (summary — full: docs/site-model.md)

JSF 14 + PrimeFaces, `/faces/*.xhtml`, state in POSTs with rotating
`ViewState`; PF execute/render are **space-joined**, PF serializes whole
form per partial post; datagrid paging via `<id>_pagination/_first/_rows`;
ALB sticky cookies + `JSESSIONID`; FORM auth at `/j_security_check`.

## Working loop (per area)

1. Read the area doc below (conventions, payloads, gotchas).
2. Probe in the existing browser session (or httpx, read-only first):
   URL, form ids, payload + response shapes, success **and** failure path.
3. Write/update `docs/<NN>-<area>.md` (status, URLs, ids, payloads, results,
   CLI implication, verification) + index row in `docs/README.md`.
4. Implement; offline tests; live-verify read-only before any mutating run.
5. Report; wait for confirmation before the next area.

Done = reproducible from the doc alone, ~90–99% reliable.

## Layout (keep every file ≤ ~150 lines; split by concern, never append-dump)

```
skillrack/session/    forms, client (cookies), login, flow, profile
skillrack/problems/   models, parsers_*, nav, paging(+fetch), crawl, cache, learn, api
skillrack/solver/     captcha(+bitmap), captcha_store/entry, editor(+parts), ajax*, payload, entry, api, run
skillrack/site.py     Skillrack library facade (automation API) + site_mirror.py
skillrack/watch/      facade/worker/ops/mirror/browser discovery (best-effort)
skillrack/stats/      aggregate (reports shim), code, mcq, score analysis
skillrack/leaderboards/  board (fetch) + format (render)
skillrack/updater/      layout/manifest/archive/fetch/apply (binary self-update)
packaging/              PyInstaller entry + spec (onedir binaries)
skillrack/credentials/  store facade + keyring_backend/file_backend
skillrack/cli/        context, *_cmds, parser(s), main, interactive*, ui, prompter, captcha_prompt
skillrack/            htmlutil.py, partial.py, config.py (shared primitives/core)
tests/                    split by concern (+ support.py, fixtures_*.py)
scripts/solve_captcha.py  captcha decode helper (mirrors solver/captcha.py)
scripts/                stamp_version/package_binary/make_release_manifest + install.sh/.ps1
user_scripts/             library-driven personal automations (solve_easy_level2.py)
```
Docs naming: `NN-kebab-case.md` in exploration order. Gitignored, never
commit: `.auth/`, `.playwright-cli/`, `traces/`, `dumps/`, `logs/`, `lab/`.

## Doc map

| Need | Read |
|---|---|
| Current state / next step | `docs/HANDOFF.md` then `docs/ROADMAP.md` |
| Browser driving | `docs/browser-protocol.md` |
| JSF/PF model, solver rules | `docs/site-model.md` |
| Login/session/profile CLI | `docs/01-login.md` |
| Problems → solver → crawl | `docs/02-problems.md` |
| Daily challenge gate | `docs/03-daily-challenge.md` |
| Contests (read-only) | `docs/04-contests-tests.md` |
| Profile/stats/leaderboards | `docs/05-profile-stats.md` |
| Programs/courses + View Solved | `docs/06-programs-courses.md` |
| All routes/actions index | `docs/07-action-map.md` |
| Platforms, credential/captcha fallback, device checklist | `docs/09-platforms.md` |
| Binary releases, install layout, self-update | `docs/12-binary-install-update.md` |
