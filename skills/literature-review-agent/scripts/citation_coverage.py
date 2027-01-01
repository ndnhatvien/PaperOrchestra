#!/usr/bin/env python3
"""Check actual citation coverage, refusing invalid pools and foreign keys."""
import argparse
import json
import math
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared"))
from tex_citations import extract_cited_keys


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tex", required=True)
    p.add_argument("--pool", required=True)
    p.add_argument("--threshold", type=float, default=0.90)
    a = p.parse_args()
    try:
        papers = json.loads(Path(a.pool).read_text(encoding="utf-8"))["papers"]
        if not isinstance(papers, list) or not papers:
            raise ValueError("pool must contain papers")
        keys = [p["bibtex_key"] for p in papers]
        if any(not isinstance(k, str) or not k.strip() for k in keys) or len(set(keys)) != len(keys):
            raise ValueError("pool keys must be nonempty and unique")
        if not math.isfinite(a.threshold) or not 0 <= a.threshold <= 1:
            raise ValueError("threshold must be in [0,1]")
        cited = extract_cited_keys(Path(a.tex).read_text(encoding="utf-8"))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    pool = set(keys)
    n = len(cited & pool)
    required = math.ceil(a.threshold * len(pool))
    print(f"Coverage: {n}/{len(pool)} = {100*n/len(pool):.1f}% (requires {required})")
    foreign = cited - pool
    if foreign:
        print("FAIL: citations outside verified pool: " + ", ".join(sorted(foreign)))
    if n < required:
        print("FAIL: uncited pool keys: " + ", ".join(sorted(pool - cited)))
    return int(bool(foreign) or n < required)


if __name__ == "__main__":
    sys.exit(main())
