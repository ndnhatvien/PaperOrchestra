#!/usr/bin/env python3
"""Inventory cited occurrences and numeric claims; verify human-attested local anchors.

Exact excerpts and hashes establish traceability, not semantic support or authenticity.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from claim_evidence_gate import extract_claims, claim_id
from integrity_io import digest, load_json, nonempty, scoped

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shared"))
from tex_citations import CITE_RE, strip_comments

SOURCE_INPUTS = ("final/paper.tex", "final/refs.bib", "citation_pool.json",
                 "inputs/experimental_log.md")


def current(root):
    return {name: digest(scoped(root, name)) for name in SOURCE_INPUTS}


def occurrences(text):
    """Preserve line numbers through comment/verbatim removal. IDs include occurrence order."""
    clean = strip_comments(text)
    clean = re.sub(r"\\begin\{(?:verbatim\*?|lstlisting|minted)\}.*?\\end\{(?:verbatim\*?|lstlisting|minted)\}",
                   lambda m: "\n" * m.group().count("\n"), clean, flags=re.S)
    rows = []
    for i, match in enumerate(CITE_RE.finditer(clean), 1):
        if match.group().startswith(r"\nocite"):
            continue
        for j, key in enumerate(match.group(1).split(","), 1):
            key = nonempty(key.strip(), "citation key")
            ident = hashlib.sha256(f"{i}|{j}|{key}|{match.group()}".encode()).hexdigest()[:20]
            rows.append({"id": ident, "key": key,
                         "line": clean.count("\n", 0, match.start()) + 1,
                         "command": match.group()})
    return rows


def inventory(root):
    root = Path(root).resolve()
    tex = scoped(root, SOURCE_INPUTS[0]).read_text(encoding="utf-8")
    return {"schema": 1, "hashes": current(root),
            "citations": occurrences(tex),
            "claims": [{"id": claim_id(c), "section": c.section, "value": c.value,
                        "claim": c.sentence} for c in extract_claims(tex)]}


def normalized(text):
    return " ".join(text.split())


def positive_integer(x):
    if type(x) is not int or x < 1:
        raise ValueError("locator must be a positive integer")
    return x


def anchor(root, row):
    if not isinstance(row, dict):
        raise ValueError("invalid evidence anchor")
    rel = nonempty(row.get("path"), "evidence path")
    # Explicit local sources only; avoid using generated manuscript as its own evidence.
    if not rel.startswith(("evidence/", "inputs/")):
        raise ValueError("evidence must be an approved local file in evidence/ or inputs/")
    src = scoped(root, rel)
    actual = digest(src)
    if row.get("sha256") != actual:
        raise ValueError(f"stale source: {rel}")
    excerpt = normalized(nonempty(row.get("excerpt"), "excerpt"))
    if len(excerpt) < 8:
        raise ValueError("excerpt too short to locate")
    loc = nonempty(row.get("locator"), "source locator (page/table/line)")
    if src.suffix.lower() == ".pdf":
        page = positive_integer(row.get("page"))
        if page > 10000:
            raise ValueError("PDF page out of range")
        proc = subprocess.run(["pdftotext", "-f", str(page), "-l", str(page),
                               "-layout", str(src), "-"], capture_output=True,
                              text=True, timeout=30, check=False)
        if proc.returncode != 0 or not proc.stdout.strip():
            raise ValueError(f"PDF text unavailable at page {page}: {rel}")
        content = proc.stdout
    elif src.suffix.lower() in (".txt", ".md", ".csv", ".tsv", ".json", ".log"):
        start, end = positive_integer(row.get("start_line")), positive_integer(row.get("end_line"))
        lines = src.read_text(encoding="utf-8").splitlines()
        if end < start or end > len(lines) or end-start > 200:
            raise ValueError(f"invalid line range: {rel}")
        content = "\n".join(lines[start-1:end])
    else:
        raise ValueError(f"unsupported source format: {rel}")
    if excerpt not in normalized(content):
        raise ValueError(f"excerpt not found at declared locator: {rel} {loc}")
    if digest(src) != actual:
        raise ValueError(f"source changed during verification: {rel}")
    return actual


def verify(root, review):
    root = Path(root).resolve()
    data = inventory(root)
    if (review.get("schema") != 1 or review.get("hashes") != data["hashes"]
            or review.get("reviewed_all_claims_and_citations") is not True):
        raise ValueError("missing or stale human source review")
    nonempty(review.get("reviewer"), "human reviewer")
    pool = load_json(scoped(root, "citation_pool.json"))
    keys = {p["bibtex_key"] for p in pool["papers"]}
    identities = {}
    for kind in ("citations", "claims"):
        rows = review.get(kind)
        expected = {r["id"]: r for r in data[kind]}
        if not isinstance(rows, list):
            raise ValueError(f"{kind}: expected list")
        seen = set()
        for row in rows:
            ident = row.get("id")
            if ident not in expected or ident in seen:
                raise ValueError(f"{kind}: invalid or duplicate ID {ident}")
            seen.add(ident)
            if row.get("status") != "supported":
                raise ValueError(f"{kind}: unresolved human assessment {ident}")
            nonempty(row.get("reason"), "human support rationale")
            if kind == "citations":
                key = expected[ident]["key"]
                if row.get("key") != key or key not in keys:
                    raise ValueError(f"citation key mismatch: {ident}")
                identity = nonempty(row.get("source_identity"), "reviewer-checked primary source identifier").strip()
                if identities.setdefault(key, identity) != identity:
                    raise ValueError(f"inconsistent primary-source identity for {key}")
            anchors = row.get("anchors")
            if not isinstance(anchors, list) or not anchors:
                raise ValueError(f"missing source anchors: {ident}")
            for item in anchors:
                if kind == "citations" and not str(item.get("path", "")).startswith("evidence/"):
                    raise ValueError("literature citations require primary evidence/ source, not experimental log")
                anchor(root, item)
        if seen != set(expected):
            raise ValueError(f"{kind}: incomplete coverage ({len(seen)}/{len(expected)})")
    if current(root) != data["hashes"]:
        raise ValueError("manuscript or inputs changed during verification")
    return {"citations": len(data["citations"]), "claims": len(data["claims"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("inventory", "verify"))
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--review", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "inventory":
            print(json.dumps(inventory(args.workspace), indent=2, ensure_ascii=False))
        else:
            if args.review is None:
                raise ValueError("human-authored --review required")
            print(json.dumps(verify(args.workspace, load_json(args.review))))
            print("PASS: local anchors and hashes match; scientific support is human-attested.")
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.TimeoutExpired) as exc:
        print(f"BLOCK: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
