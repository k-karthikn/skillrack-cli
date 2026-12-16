# Architecture (library facade branch, 2026-12-15)

## Layers (bottom-up; each only depends downward)

```
site.py (Skillrack facade) ──► problems/ solver/ stats/ leaderboards/
        │                            │            │
        └─► session/ ──► config / credentials/   │
cli/ (thin: parse args → facade/functions → print) ┘
watch/ (optional headed mirror, worker thread)
partial.py / htmlutil.py / htmltext.py / httputil.py (shared primitives)
```

Package layout (one concern per subpackage, flat modules only for shared
primitives and the `site`/`partial`/`config` core):

| Package | Modules |
|---|---|
| `credentials/` | `store.py` (facade) + `keyring_backend.py` + `file_backend.py` |
| `stats/` | `aggregate.py` (reports shim) + `code.py` + `code_parse.py` + `mcq.py` + `score.py` + `score_parse.py` |
| `leaderboards/` | `board.py` (fetch) + `parse.py` + `format.py` (rendering) |
| `watch/` | `facade.py` + `worker.py` + `ops.py` + `scripts.py` + `captcha.py` + `mirror.py` + `browser.py` |
| `updater/` | `layout.py` + `manifest.py` + `archive.py` + `fetch.py` + `stage.py` + `apply.py` |

Each package `__init__.py` re-exports its public names, so callers keep
using `from .. import stats` / `stats.score.fetch_score_analysis(...)`.

- **session** — httpx client, cookies (0600 json), container FORM login
  with www/apex fallback, profile gate. No printing, no CLI knowledge.
- **problems** — JSF navigation (nav), parsers, datagrid paging,
  crawl+cache, Level-1 learn/harvest, solved counts. All read-only
  except drill-down POSTs that only move server-side view state.
- **solver** — captcha bitmap decoding (Pillow, exact glyph lookup),
  editor discovery (free/multifib by DOM, never by title),
  snapshot-before-Run (CODETRACK free only), Ajax Run + result poll,
  entry (captcha submit), `captcha_store`/`captcha_entry` (save raw PNG;
  `CaptchaChallenge`; non-fatal `CaptchaRequired(SolverError)` carrying
  `image_path`/`directory`/`program_id`; optional `captcha_prompt`).
- **stats / leaderboards** — read-only report surfaces (`stats/` splits
  lists (MCQ/code) from `score.py` analysis; `leaderboards/` splits
  fetching from formatting).
- **site.Skillrack** — the automation API: one client, cached account,
  every area as a method, watch post-hoc mirroring. `open_problem` /
  `solve_problem` accept `captcha_out`/`captcha_dir`/`captcha_prompt`/
  `captcha_answer`; decode failure surfaces `solver.CaptchaRequired` so
  callers can retry without restarting. **This is the intended embedding
  surface** (see `examples/automation_loop.py`).
- **cli** — argparse + printing only; interactive mode reuses the same
  library functions via a Prompter abstraction.

## Request lifecycle (why replays are necessary)

JSF views are server-side session state keyed by rotating ViewState.
Each drill step POSTs the previous page's form; reusing an older
ViewState from a cached page returns the *wrong branch's* data
(verified: single-pass crawl produced duplicates). So every
navigation replays its chain — correctness over request count.
Within one process, reuse is safe only via the latest response's
ViewState (paging does this).

## Policies

- **Retries:** GETs only (3 attempts, exp. backoff) in `problems.nav`.
  POSTs are never retried (non-idempotent).
- **Caching:** crawl results only (complete crawls, 15-min TTL,
  sha256-keyed JSON, atomic replace) in `problems/cache.py`.
- **Watch:** post-hoc headed-browser replay on a worker thread
  (Playwright sync API would poison the main thread's event loop and
  break prompts). Mirroring *during* httpx ops corrupts ViewState.
- **Credentials:** `credentials/store.py` facade over
  `credentials/keyring_backend.py` (OS keyring) and
  `credentials/file_backend.py` (`$CONFIG_DIR/credentials.json`, atomic
  0600 fallback for keyring-less devices such as Android Termux/proot);
  `SKILLRACK_CREDENTIAL_STORE=auto|keyring|file`;
  `SKILLRACK_PASSWORD` read-only env override. `status`/`whoami` report
  the active backend; `logout` clears keyring + file + cookies.
- **Secrets:** passwords in OS keyring or private 0600 file fallback;
  cookies 0600 in platform config dir; debug traces print cookie names
  only. Never commit/paste secrets.
- **Platforms:** `config.config_dir()` picks Windows `%APPDATA%`,
  macOS Application Support, or XDG/`~/.config`; `SKILLRACK_CONFIG_DIR`
  overrides all. Missing Pillow degrades captcha to manual fallback;
  missing Playwright/unsupported Android watch only warns.
  Details + manual device checklist: `docs/09-platforms.md`.

## Adding an area (checklist)

1. Map it read-only first (docs/NN + HANDOFF/ROADMAP updates).
2. Parser as pure function over HTML → unit test with fixture.
3. Fetch function in the owning package (≤150-line files).
4. Facade method on `Skillrack` (one-liner delegate) + CLI command.
5. Live-verify read-only; mutating actions need explicit approval.

## Performance notes

- Crawl of the full catalogue (518 problems) ≈ 8–12 min sequential —
  dominated by per-set chain replays (inherent, see above) and the
  site's latency; parallel sessions would need separate logins and
  risk account throttling — not recommended.
- Captcha decode: exact bitmap lookup (~0.5 ms/native PNG); unknown formats
  abstain to the manual saved-PNG prompt.
- Leaderboard `page=0` parses the initial GET (no extra post).
