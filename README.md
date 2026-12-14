# skillrack-cli

A terminal client for [skillrack.com](https://skillrack.com) (Jakarta Faces +
PrimeFaces, driven over plain `httpx` form POSTs — no browser automation in
the client itself).

## Install

```sh
uv sync
uv run skillrack-cli --help
```

## Usage

```sh
skillrack-cli                       # interactive menu (TTY only; --solution sol.py preset)
skillrack-cli login                 # password -> OS keyring, cookies cached 0600
skillrack-cli whoami                # verify the cached session
skillrack-cli profile show          # unlock the profile gate, print profile

skillrack-cli problems levels
skillrack-cli problems categories --level 2
skillrack-cli problems tracks    --level 2 --category 0
skillrack-cli problems sets      --level 2 --category 0 --track 1
skillrack-cli problems list      --level 2 --category 0 --track 1 --set 0 [--page N]
skillrack-cli problems show      --level 2 --category 0 --track 1 --set 0 --program-id 9866
skillrack-cli problems crawl     --level 2 --out catalogue.json [--max-problems N]

# Solver (captcha OCR assist; a successful real run marks the problem solved)
skillrack-cli problems solve --level 2 --category 0 --track 1 --set 0 \
  --program-id 9862 --blanks "void,int N,N>0,N-1,N" \
  --custom-input "5" --custom-expected "1 2 3 4 5"     # safe custom test
```

Credentials live in the OS keyring (service `skillrack-cli`); the session
cache is `~/.config/skillrack/cookies.json` (0600). Passwords never go
through argv. `login --debug` prints a cookie-names-only trace on failure.

## Tests

```sh
uv run python -m unittest discover -s tests   # offline, mocked transport
```

## Docs

Exploration notes (the evidence every command is built on), working
agreement, and current status live in `docs/` — start with
[`docs/HANDOFF.md`](docs/HANDOFF.md), then `AGENTS.md`.
