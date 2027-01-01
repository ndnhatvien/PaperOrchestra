#!/usr/bin/env python3
"""
validate_pool.py — Validate and auto-fix citation_pool.json before it is
passed to bibtex_format.py or the Section Writing Agent.

Catches the two most common schema errors produced by the Literature Review
Agent and fixes them in place with --fix.

Error 1 — Authors as plain strings (WRONG format for bibtex_format.py):
    WRONG:   "authors": ["Alice Smith", "Bob Jones"]
    CORRECT: "authors": [{"name": "Alice Smith"}, {"name": "Bob Jones"}]

Error 2 — Missing required fields (title, year). These cause bibtex_format.py
    to emit incomplete entries. Reported as errors, not auto-fixed.

Also checks that the pool has the top-level keys that downstream scripts
expect: "papers", "min_cite_paper_count".

Exit codes:
    0  Pool is valid (or was fully fixed with --fix)
    1  Unrecoverable errors remain (missing required fields, no papers)

Usage:
    python validate_pool.py --pool workspace/citation_pool.json
    python validate_pool.py --pool workspace/citation_pool.json --fix
"""
import argparse
import json
import sys

REQUIRED_PAPER_FIELDS = ["title", "year"]
RECOMMENDED_PAPER_FIELDS = ["paperId", "abstract", "venue", "authors"]
REQUIRED_TOP_FIELDS = ["papers", "min_cite_paper_count"]


def validate_and_fix(pool: dict, fix: bool) -> tuple[list[str], list[str], int]:
    """
    Returns (errors, warnings, n_fixed).
    If fix=True, mutates pool in place where possible.
    """
    errors: list[str] = []
    warnings: list[str] = []
    n_fixed = 0

    import math
    if not isinstance(pool, dict):
        return ["pool must be an object"], [], 0
    papers = pool.get("papers")
    if not isinstance(papers, list) or not papers:
        return ["papers must be a nonempty list"], [], 0
    expected = math.ceil(.9 * len(papers))
    if type(pool.get("min_cite_paper_count")) is not int or pool["min_cite_paper_count"] != expected:
        if fix:
            pool["min_cite_paper_count"] = expected
            n_fixed += 1
        else:
            errors.append("invalid min_cite_paper_count")
    for i, paper in enumerate(papers):
        label = f"paper #{i}"
        if not isinstance(paper, dict):
            errors.append(f"{label}: must be an object")
            continue
        if not isinstance(paper.get("title"), str) or not paper["title"].strip():
            errors.append(f"{label}: missing required title")
        if type(paper.get("year")) is not int or not 1000 <= paper["year"] <= 9999:
            errors.append(f"{label}: invalid year")
        authors = paper.get("authors")
        if isinstance(authors, list) and authors and all(isinstance(a, str) and a.strip() for a in authors) and fix:
            paper["authors"] = authors = [{"name": a} for a in authors]
            n_fixed += 1
        if not isinstance(authors, list) or not authors or any(
            not isinstance(a, dict) or not isinstance(a.get("name"), str) or not a["name"].strip()
            for a in authors
        ):
            errors.append(f"{label}: invalid authors")
        if not any(paper.get(k) for k in ("paperId", "doi")) and not (paper.get("externalIds") or {}):
            warnings.append(f"{label}: no stable external identifier; verify manually")
        for field in ("abstract", "venue"):
            if not paper.get(field):
                warnings.append(f"{label}: missing {field}")
    return errors, warnings, n_fixed


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pool", required=True, help="citation_pool.json path")
    p.add_argument("--fix", action="store_true",
                   help="Auto-fix recoverable errors (authors format) and write back")
    p.add_argument("--final", action="store_true", help="Require strong cross-index or explicit human primary-source verification")
    p.add_argument("--quiet", action="store_true",
                   help="Suppress warnings, only show errors")
    args = p.parse_args()

    try:
        with open(args.pool, encoding="utf-8") as f:
            pool = json.load(f)
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    errors, warnings, n_fixed = validate_and_fix(pool, fix=args.fix)
    if args.final and not errors:
        for paper in pool["papers"]:
            cv = paper.get("cross_verification")
            strong = isinstance(cv, dict) and cv.get("confidence") == "high"
            if not strong:
                review = paper.get("primary_source_review")
                if not isinstance(review, dict) or review.get("verified") is not True or not all(isinstance(review.get(k), str) and review[k].strip() for k in ("source", "reviewer", "locator")):
                    errors.append(f"unverified citation: {paper.get('title')}")

    if not args.quiet:
        for w in warnings:
            print(f"WARN: {w}")

    had_errors = bool(errors)
    for e in errors:
        print(f"ERROR: {e}", file=sys.stderr)

    if had_errors:
        print(
            "\nTip: re-run with --fix to auto-correct recoverable issues (authors format).",
            file=sys.stderr,
        )
        return 1

    if n_fixed > 0:
        with open(args.pool, "w") as f:
            json.dump(pool, f, indent=2, ensure_ascii=False)
        print(f"OK: {n_fixed} paper(s) auto-fixed and written back to {args.pool}")

    n = len(pool.get("papers", []))
    if not had_errors and n_fixed == 0:
        print(f"OK: {n} papers validated — no errors")
    elif n_fixed > 0 and not errors:
        print(f"OK: {n} papers validated after auto-fix")

    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
