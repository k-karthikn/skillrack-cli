#!/usr/bin/env python3
"""Benchmark the captcha solver against a labelled corpus.

Usage:
    uv run python scripts/benchmark_captcha.py CAPTCHA_DIR [answers.tsv]

Labels come from a `filename<TAB>answer` TSV (default: answers.tsv inside
the directory), or from a leading integer in each PNG filename
(`56_capture.png`). Exits non-zero if any answer is wrong -- a wrong
answer is worse than abstaining. Abstentions are reported, not failed:
they trigger the existing human fallback.
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

from skillrack.solver.captcha import solve_captcha_png


def load_labels(directory: Path, tsv: Path | None) -> dict[str, int]:
    """Read labels from the TSV, else from a numeric filename prefix."""
    labels: dict[str, int] = {}
    if tsv is not None:
        for line in tsv.read_text().splitlines():
            if not line.strip() or line.startswith("#"):
                continue
            name, answer = line.split()[:2]
            labels[name] = int(answer)
        return labels
    for path in directory.glob("*.png"):
        match = re.match(r"(\d+)", path.name)
        if match:
            labels[path.name] = int(match.group(1))
    return labels


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    directory = Path(sys.argv[1])
    default_tsv = directory / "answers.tsv"
    tsv = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    if tsv is None and default_tsv.exists():
        tsv = default_tsv
    labels = load_labels(directory, tsv)
    if not labels:
        print(f"no labelled captchas found in {directory}", file=sys.stderr)
        return 2

    stats: Counter[str] = Counter()
    for name, expected in sorted(labels.items()):
        path = directory / name
        if not path.exists():
            print(f"{name}: SKIP (missing file)")
            stats["missing"] += 1
            continue
        got = solve_captcha_png(path.read_bytes())
        if got is None:
            stats["abstained"] += 1
            verdict = "ABSTAIN"
        elif got == expected:
            stats["solved"] += 1
            verdict = "OK"
        else:
            stats["wrong"] += 1
            verdict = f"WRONG (got {got}, want {expected})"
        print(f"{name}: {verdict}")

    total = sum(stats.values())
    print(f"\nsolved {stats['solved']}/{total}, "
          f"abstained {stats['abstained']}/{total}, "
          f"wrong {stats['wrong']}/{total}")
    return 1 if stats["wrong"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
