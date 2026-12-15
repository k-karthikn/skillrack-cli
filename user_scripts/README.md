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

# 2. Solve up to 6, watching the headed browser navigate to each editor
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

### The editor is not always empty

The library posts `txtCode=<code>`, which **replaces** the textarea, so the
same payload cannot be pasted blindly into every problem
(`docs/02-problems.md`, contracts C1–C6). Before running, the script reads the
opened editor's `initial_code` and picks a strategy (`easy_formats.py`):

| What the editor already holds | What gets posted |
|---|---|
| empty | the payload |
| `#Your code below` / `// Write your code here` marker | payload inserted **at** the marker, scaffolding kept |
| function/class skeleton (`int f(...) { }`, `def f(): pass`) | payload as-is if it restates the signature, else the body is merged into the skeleton |
| pre-filled program / `main()` boilerplate | payload, but only if it is a whole program (`main` / `if __name__`) |
| anything else | **refused** unless `--allow-replace` |

That refusal is the point: a bare body or a bare snippet dropped over a
pre-filled program loses the code that made it compile. `--allow-replace`
exists for the rare case where you know the payload really is complete.

Checked offline against all 893 recorded statements: 431 replace a pre-filled
program, 59 restate a signature, 15 insert at a marker, 1 merges into a
skeleton body, 8 are multifib, 0 refused.
If no payload exists, the statement is printed and the script prompts for a
path; a blank answer skips that problem. Captcha OCR failure saves the PNG and
asks for the answer in the terminal (`skillrack_cli.cli.captcha_prompt`).

The watch browser runs its **own login session** (so it cannot disturb the
httpx editor's ViewState) and navigates **live, before each run**: it drills
down to the problem's editor and solves its own captcha by OCR, so you see the
actual problem page while httpx does the solve. After the run it displays the
submitted code/blanks in that editor and screenshots it (`watch-shots/`).
Clicking in that browser does not drive the solve — evaluation still happens
in the httpx session, with results printed in the terminal.

Two quirks worth knowing:

- The button id is resolved **before** the run. A passing run removes the
  problem from the list, so resolving afterwards finds nothing — that was a
  real bug here (browser opened, logged in, and never navigated).
- If the browser's captcha OCR fails, it stays on the gate page and prints a
  warning; the solve still proceeds. Mirror failures warn on stderr, they
  never block a solve and never fail silently.
