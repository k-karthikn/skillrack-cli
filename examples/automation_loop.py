"""Example automation loop: solve ready-made files via the library facade.

Usage (custom tests only by default — marks nothing solved):
    uv run python examples/automation_loop.py solutions.json
    uv run python examples/automation_loop.py solutions.json --real

solutions.json format:
    {"9862": {"level": 2, "category": 0, "track": 1, "set": 0,
              "blanks": ["void", "int N", "N>0", "N-1", "N"]},
     "7866": {"level": 2, "category": 0, "track": 0, "set": 0,
              "file": "sol/7866.c", "custom": ["", "Skill\\nRack"]}}

A passing REAL run marks the problem solved — only pass --real with
explicit approval for every listed problem.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from skillrack_cli import Skillrack  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("solutions_json")
    parser.add_argument("--real", action="store_true",
                        help="real runs (marks solved); default: custom tests only")
    args = parser.parse_args()

    plan = json.loads(Path(args.solutions_json).read_text(encoding="utf-8"))
    site = Skillrack(watch=False)
    account = site.ensure()
    if account is None:
        print("not logged in -- run `skillrack-cli login` first", file=sys.stderr)
        return 1
    print(f"logged in as {account.name}")

    failures = 0
    for pid, spec in plan.items():
        code = Path(spec["file"]).read_text(encoding="utf-8") if spec.get("file") else None
        custom = None
        if not args.real:
            custom = tuple(spec.get("custom", ["", ""]))
        result = site.solve_problem(
            spec["level"], spec["category"], spec["track"], spec["set"],
            program_id=int(pid), code=code,
            blanks=spec.get("blanks"), custom=custom,
        )
        status = "PASS" if result.success else "FAIL"
        failures += 0 if result.success else 1
        print(f"{pid}: {status} — {result.text.splitlines()[0] if result.text else ''}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
