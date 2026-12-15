# User scripts

Small automation built on the `skillrack_cli` library (not the CLI). Nothing
here runs on import; each script is a `__main__` with `--plan` where useful.

## `solve_easy_level2.py` — solve N easy Level-2 problems with a browser watch

Picks the **most-solved-by-others** unsolved problems of a level (`solved_by`
from the catalogue, descending), then for each: opens it (captcha), fills the
solution, and does a **real Run**. The site only lists problems this account
has not solved, so every candidate is genuinely still owed.

⚠️ A passing Run **marks the problem solved** and cannot be undone. `--plan`
touches nothing; without `--yes` the script asks once before starting.

```sh
cd ~/Projects/skillrack-cli

# 1. Preview (read-only; reuses the `problems crawl` cache for 15 min)
uv run python user_scripts/solve_easy_level2.py --plan

# 2. Solve up to 6, with the headed browser replaying each drill-down
uv run python user_scripts/solve_easy_level2.py --count 6

# Other knobs
--level 2          # which level to pick from (default 2)
--attempts 12      # rows to try if some fail (default 2 × count)
--match 'string'   # only titles matching this regex
--refresh          # ignore the cached catalogue (re-crawl, minutes)
--no-watch         # no browser
--yes              # no confirmation prompt
```

Solutions are loaded by ProgramID from `--solutions-dir` (default
`~/Projects/skillrack-solutions/solutions`), extension-first:

| File | Editor | Content |
|---|---|---|
| `<pid>.blanks` | multifib | JSON array of strings, one per blank |
| `<pid>.py` | free | Python source (most Level-2 problems) |
| `<pid>.c` | free | C source |
| `<pid>.cpp` | free | C++ source |
| `<pid>.java` | free | Java source |

The submission language is resolved from the extension against the editor's
own `<select>` options (e.g. `.py` → "Python3 (3.12)"), so the site receives a
value it knows. If no option matches, it warns and keeps the editor default.
If no payload exists, the statement is printed and the script prompts for a
path; a blank answer skips that problem. Captcha OCR failure saves the PNG and
asks for the answer in the terminal (`skillrack_cli.cli.captcha_prompt`).

The watch is a **post-hoc replay**: the httpx session does the real work, then
the headed browser replays the drill-down so you can see where it went
(`watch/`, screenshots in `watch-shots/`). Clicking in that browser does not
drive the solve — it is a viewer.
