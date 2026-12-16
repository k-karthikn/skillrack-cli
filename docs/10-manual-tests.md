# Manual tests

Run each block, compare against the expected result underneath. Output listings are
abbreviated to first/last rows and counts.

## 1. Auth

```sh
uv run skillrack-cli login   # prompts for password if no --user given
uv run skillrack-cli login --user 123456789012@vec --debug
```

Expected (`--debug`): prompts `SkillRack password:` + `Repeat password:`, then

```
logged in as TEST USER (123456789012@vec)
session cached in ~/.config/skillrack/cookies.json (host: https://www.skillrack.com)
password stored in Keyring (SecretService)
```

```sh
uv run skillrack-cli status
uv run skillrack-cli whoami
```

Expected:
- `status`: config dir/file present, cookies present, username set, password `stored` in keyring.
- `whoami`: name, roll, login id, `session: authenticated`, stored password: yes.

## 2. Profile

```sh
uv run skillrack-cli profile --help   # subcommand: show (unlock gate with stored password)
uv run skillrack-cli profile show
```

Expected: unlocks with stored password and prints the profile (plans: STANDARD/PRO/
Daily Challenge/Aptitude MCQ = Yes, valid till 31-May-2028, Id/ResumeId, college details).

> NOTE: `profile show` dumps all page elements (nav, editor-theme and language lists,
> wallet text, …) — mostly unimportant. Needs variables storing only the needed fields.

## 3. Problems: categories / tracks / sets

```sh
uv run skillrack-cli problems categories --level 1   # 0 C, 1 Java, 2 Python, 3 C++, 4 SQL, 5 DS in C (all [Standard]); 6 DS in Java [Pro]
uv run skillrack-cli problems categories --level 2   # 0 KICKSTART for ABSOLUTE Beginner [Standard]
uv run skillrack-cli problems categories --level 3   # 0 MNC Companies (TCS/CTS/WIPRO/INFOSYS) [Standard]
uv run skillrack-cli problems categories --level 4   # 0 Data Structures & Algorithms [Standard]
uv run skillrack-cli problems categories --level 5   # 0 Product Companies [Pro]
uv run skillrack-cli problems categories --level 6   # 0 Dream Product Companies [Pro]; 1 Mini Projects [Pro]
uv run skillrack-cli problems tracks --level 1 --category 0   # 0 C Hands-On (161 units), 1 C-INTRO (115), 2 C-STARTER, 3+ C video tracks, …
uv run skillrack-cli problems tracks --level 6 --category 0   # 0 STRING, 1 GREEDY, 2 PERMUTATION & COMBINATION, 3 BACKTRACKING, 4 DP, 5 GRAPH THEORY, 6 REGEX
uv run skillrack-cli problems sets --level 1 --category 0 --track 0   # 29 sets (0=C-H001 … 28=C-H029 Pre-Processor Directives)
uv run skillrack-cli problems sets --level 6 --category 0 --track 0   # 0 String Algorithms - Part 001 (All, 5 challenges)
uv run skillrack-cli problems sets --level 6 --category 0 --track 1   # 0 Greedy Algorithms SET - 001 (All, 5 challenges)
```

> Level 100 (`list --level 100 …`) only lists the first Prime item with `[None]` id —
> incomplete. Ignored: plan is to remove level 100 (Prime plan not needed).

## 4. Problems: list / show

```sh
uv run skillrack-cli problems list --level 2 --category 0 --track 0 --set 0 | head -50  # ids 7866…7904
uv run skillrack-cli problems list --level 2 --category 0 --track 0 --set 0 | wc -l      # 39
uv run skillrack-cli problems list --level 2 --category 0 --track 0 --set 0 --page 3     # last page: 7896…7904 (9 rows)

uv run skillrack-cli problems list --level 2 --category 0 --track 1 --set 0 | head -50   # 9863…9866 recursive-function problems
uv run skillrack-cli problems list --level 6 --category 0 --track 1 --set 0               # 8827, 8828, 8830, 9661, 9709

# invalid indexes must error, not crash:
uv run skillrack-cli problems list --level 2 --category 1 --track 0 --set 0   # category index 1 not found (available: [0])
uv run skillrack-cli problems list --level 2 --category 2 --track 0 --set 0   # category index 2 not found (available: [0])
uv run skillrack-cli problems list --level 2 --category 0 --track 1 --set 1   # set index 1 not found (available: [0])
uv run skillrack-cli problems list --level 6 --category 0 --track 0 --set 1   # set index 1 not found (available: [0])
```

```sh
uv run skillrack-cli problems show --level 2 --category 0 --track 1 --set 0 --program-id 9863 --captcha-out /tmp/cap.png
# → ProgramID 9863, "Recursive Function - printNTo1", captcha image saved to /tmp/cap.png
uv run skillrack-cli problems show --level 2 --category 0 --track 0 --set 0 --program-id 7904
# → 7904 "Multiply Two Numbers"; captcha: present (use --captcha-out to save the image)
uv run skillrack-cli problems show --level 1 --category 1 --track 0 --set 0 --problem 0
# → 1626 "Primitive Data Types - char" (Java-H001 set)
```

## 5. Solver (multifib, failure path)

```sh
uv run skillrack-cli problems solve --level 2 --category 0 --track 1 --set 0 --program-id 9863 \
            --blanks "void,int N,N>=0,N+1,N" --custom-input "3" --custom-expected "1 2 3"
```

Expected failure rendering: `editor: multifib (languages: C (gcc 8.x)=2)`, blanks (5)
shown, then `Code did not pass the execution` with Input / Expected Output (empty) /
Your Program Output starting `3 4 5 6 7 8 9 10 …` (blanks produce wrong output here).

## 6. Level 5 end-to-end

```sh
# 1. Category + tracks
uv run skillrack-cli problems categories --level 5                  # 0 Product Companies [Pro]
uv run skillrack-cli problems tracks --level 5 --category 0         # 10 tracks: SET 001 … SET 010

# 2. Sets: first and last track (each should show 1 set of 10)
uv run skillrack-cli problems sets --level 5 --category 0 --track 0
uv run skillrack-cli problems sets --level 5 --category 0 --track 9

# 3. Problem list (expect exactly 10 rows; track 0 ids end at 3448)
uv run skillrack-cli problems list --level 5 --category 0 --track 0 --set 0   # 3159, 3440…3448
uv run skillrack-cli problems list --level 5 --category 0 --track 9 --set 0 | tail -3  # …15175, 15176, 15177

# 4. Detail on a mid-list problem
uv run skillrack-cli problems show --level 5 --category 0 --track 0 --set 0 --program-id 3448
# → 3448 "Step Number [ZH]", captcha: present
```

## 7. Team Medals (reputation, read-only)

```sh
uv run skillrack-cli medals                 # own + branch + team rankings
uv run skillrack-cli medals --students      # + student table (962 rows, 50/page)
uv run skillrack-cli medals --students --page 1 --rows 50
uv run skillrack-cli medals --filter ARUN   # first-name substring, single page
```

Expected: summary lines `Your Medals: GOLD x | SILVER x | BRONZE x`,
`Branch Medal Ranking:` (10 branches), `Teams Medal Ranking:` (17 teams);
`--students` adds `Student Medals:` rows like
`   1. NAME (BRANCH, REGN) — GOLD x | SILVER x | BRONZE x · lvl 0/10 · school n`;
`--filter ARUN` prints matching students only (first-name substring, e.g. 9 rows for ARUN);
`--rows` must be 50 (the server only honors 50 for this table).
