#!/usr/bin/env python3
"""Crawl the live level 2-6 catalogue and save every listed (unsolved) problem.

Solved problems disappear from SkillRack's lists, so the live crawl shows the
remaining unsolved set for the account. Output: JSON with one entry per
problem (level/category/track/set coords + program_id + title).

    uv run python user_scripts/live_catalogue.py --out user_scripts/live_catalogue.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from skillrack import Skillrack, problems  # noqa: E402


def entries(result: problems.CrawlResult) -> list[dict]:
    rows: list[dict] = []
    for level_row in result.data["levels"]:
        level = level_row["level"]
        for cat_row in level_row["categories"]:
            for track_row in cat_row["tracks"]:
                for i, set_row in enumerate(track_row["sets"]):
                    for item in set_row["problems"]:
                        rows.append({
                            "program_id": item["program_id"],
                            "title": item["title"],
                            "level": level,
                            "category_index": cat_row.get("index"),
                            "track_index": track_row.get("index"),
                            "set_index": i,
                            "set_title": set_row.get("title"),
                        })
    return rows


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--levels", default="2,3,4,5,6")
    ap.add_argument("--out", type=Path,
                    default=Path(__file__).with_name("live_catalogue.json"))
    args = ap.parse_args(argv)

    levels = [int(x) for x in args.levels.split(",") if x.strip()]
    site = Skillrack()
    account = site.ensure()
    print(f"account: {account.name if account else '?'}")
    result = problems.crawl_catalogue(
        site.client, levels,
        on_progress=lambda msg: print(f"  {msg}", flush=True),
    )
    rows = entries(result)
    args.out.write_text(json.dumps({
        "levels": levels,
        "complete": result.complete,
        "failures": result.failures,
        "problems": rows,
    }, indent=1), encoding="utf-8")
    print(f"\ncrawled {len(rows)} listed problems; complete={result.complete}; "
          f"failures={len(result.failures)}")
    for failure in result.failures[:20]:
        print(f"  FAIL {failure}")
    for row in rows:
        print(f"[{row['program_id']}] L{row['level']} {row['title']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
