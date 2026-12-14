# 8. Program answer / editor formats (survey)

**Status:** mapped (read-only). Verified 2026-12-14 — 92 editor opens attempted,
65 succeeded; **no Save/Run**, nothing marked solved. OCR captcha failures and
already-completed tutorial chapters are the only misses (no unknown editor
shape). Method: `skillrack_cli.solver.entry.open_editor()` over a stratified
sample of the 518-problem cache (`~/.config/skillrack/cache/`) + Level-1
tutorial chapters. Raw editor HTML kept in `/tmp/opencode/format_html/`.

## The two DOM shapes (parser already handles both)

| Shape | DOM | Parser result |
|---|---|---|
| Free code | `textarea[name=txtCode]` + Ace `ctracktxtCode` (tutor: `ctutortxtCode`), Save + Run, language select | `Editor.kind="free"` |
| Fill-in-the-blanks | `#multifibpanel`: `<pre>` fragments + small `<input type=text size=5>` boxes, Run only, no Save | `Editor.kind="multifib"`, `blank_fields` |

Within *free*, six distinct **answer contracts** exist. `Editor.initial_code`
is the only signal today; it can be empty, a skeleton, or a **complete working
program** — do not assume it is always a partial skeleton.

## Answer contracts observed

| # | Contract | What the editor starts with | Example ProgramIDs (verified) |
|---|---|---|---|
| 1 | **Write the whole program** (empty field) | `#Your code below` (InfyTQ), or truly empty | 8854; Java tutor 1659, 1626–1628 |
| 2 | **`main()` boilerplate** (most common: 31/37 in first sample) | `#include<stdio.h>\n#include<stdlib.h>\nint main()\n{\n}` | 7868–7870, 12034, 8506, 9678, 8821, 3159, all L5 sets, all L6 tracks |
| 3 | **Function signature only**, no `main` | `int findSequence(int SIZE, int *arr)\n{\n}`, `void mirror(struct Node *currentNode)`, `int lruCountMiss(...)`, `int productOfSums(...)` | 8508, 12058, 12074, 12075, 6696 (CTS 6695 from older probe) |
| 4 | **Fill in the blanks** (multifib) | Full C program with 3–5 labelled gaps, e.g. `{0}printNTo1({1}) {if({2})...}` | 9862 (older probe), 9863 (5 blanks), 9864 (5), 9865 (4), 9866 (3) — all Recursion/KICKSTART PLUS |
| 5 | **Fill missing lines at a marker** (tutor) | `import java.util.Scanner; public class Hello { ... //Your code below ... }`; statement says "Fill in the missing lines of code…" | 1629 (Java H001 chain) |
| 6 | **Modify given working code** (tutor) | Complete, runnable `public class Hello {... System.out.println(cities[1]); ...}`; statement: "Modify the program…" | 26 (Java array element) |

Sub-variants of #1: **SQL query writing** — `langs_input=8` only, empty editor,
statement supplies table DDL (`create table book(...)`) and asks for a query
(SQL-H002 5190, 5191+, SQL-H001); tutorial #1 cases put the starting code in
the *statement* (Java 1659) rather than in the editor.

## Per-format mechanics (important for the CLI)

- **Languages:** `2`=C gcc 8.x, `9`=CPP23, `1`=Java 21, `7`=Python3 3.12,
  `8`=SQL. Selector is 4-wide on most CODETRACK programs, **single-option**
  on InfyTQ (`7`), Recursion multifib (`2`), CTS/MNC function tasks (`2`),
  all tutor lessons (`1` or `8`).
- **Custom test case:** available on CODETRACK free editors *and* multifib;
  **absent** on every tutor editor (`custom_toggle=None`).
- **Snapshot poll (`snappoll`):** required before Save/Run on CODETRACK free
  editors; must **not** fire on tutor editors (view-expires) — `entry.py`
  already clears it. Multifib has no Ace/snapshot.
- **Multifib payload:** blanks are posted by their DOM names
  (`j_id_8c:<i>:j_id_8e`), with the whole PF form serialized on the poll.
- **Tutor #5/#6:** `initial_code` may contain a complete program; a successful
  run advances the chapter (`Proceed Next`), so these are state-changing.

## CLI implication

No new DOM shape found: `parse_editor()` correctly classified all 65 opened
editors (63 free, 2 multifib in sample sets; 4 Recursion multifib verified in
the second probe). The remaining distinction (empty / boilerplate / function /
marker / modify / SQL) is a *task contract*, not a different parser path. If
needed later, add an `answer_format` field inferred from `initial_code` and
`langs_input`; do not special-case by ProgramID. Existing `problems solve`
works for #1–#4; tutor #5/#6 use the same free path with snapshot disabled.

## Verification / coverage limits

- Probes: `format_probe.py` (43 opens, 37 ok), `format_probe2.py` (22/13),
  `format_probe3.py` (11/3), `format_probe4.py` (16/12) — scripts and result
  JSON in `/tmp/opencode/`.
- Misses were: 2 already-solved IDs removed from list, ~6 captcha OCR
  failures, several already-completed tutorial chapters (summary view), and
  2 wrong category indices in a retry — none revealed a new format.
- **Not covered:** Level-1 CODETRACK tracks (C-INTRO etc., not exposed by the
  CODETUTOR `sets` route), PRIME level 100 (out of scope), contests/MCQ
  (AGENTS rule 7), LAB/LACS single programs (no active rows).
