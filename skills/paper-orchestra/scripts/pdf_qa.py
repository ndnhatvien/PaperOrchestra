#!/usr/bin/env python3
"""Render all pages of the exact compiled PDF; verify a separate human visual review."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile

from integrity_io import atomic_json, digest, load_json, nonempty, scoped

MAX_PAGES = 200
CHECKS = ("text_readable", "figures_tables_readable", "no_clipping_overlap",
          "equations_references_intact", "layout_acceptable")


def compiled_pdf(root):
    pdf = scoped(root, "final/paper.pdf")
    status = load_json(scoped(root, "final/compilation_status.json"))
    hashes = status.get("hashes", {})
    if status.get("status") != "compiled":
        raise ValueError("strict compilation required")
    for name in ("paper.tex", "paper.pdf", "refs.bib"):
        if hashes.get(name) != digest(scoped(root, "final/" + name)):
            raise ValueError(f"stale compiled file: {name}")
    return pdf


def run(args):
    result = subprocess.run(args, capture_output=True, text=True, timeout=120,
                            check=False, env={**os.environ, "LC_ALL": "C"})
    if result.returncode != 0:
        raise ValueError(f"{args[0]} failed ({result.returncode}): {result.stderr[:400]}")
    return result.stdout


def render(pdf, folder):
    if not shutil.which("pdfinfo") or not shutil.which("pdftoppm"):
        raise ValueError("Poppler pdfinfo/pdftoppm unavailable; visual QA BLOCKED")
    info = run(["pdfinfo", str(pdf)])
    match = re.search(r"^Pages:\s+(\d+)\s*$", info, re.M)
    if not match or not 1 <= int(match.group(1)) <= MAX_PAGES:
        raise ValueError("invalid or excessive page count")
    pages = int(match.group(1))
    run(["pdftoppm", "-png", "-scale-to", "1600", "-f", "1", "-l", str(pages),
         str(pdf), str(folder / "page")])
    results = []
    indexed = {}
    for path in folder.glob("page-*.png"):
        m = re.fullmatch(r"page-(\d+)\.png", path.name)
        if not m or int(m.group(1)) in indexed:
            raise ValueError("unexpected rendered page name")
        indexed[int(m.group(1))] = path
    if set(indexed) != set(range(1, pages+1)):
        raise ValueError("rendered page set incomplete")
    for number, path in sorted(indexed.items()):
        with path.open("rb") as handle:
            head = handle.read(24)
        if len(head) != 24 or not head.startswith(b"\x89PNG\r\n\x1a\n") or head[12:16] != b"IHDR":
            raise ValueError("invalid rendered PNG")
        width, height = struct.unpack(">II", head[16:24])
        if not 1 <= width <= 1600 or not 1 <= height <= 1600:
            raise ValueError("invalid rendered page dimensions")
        results.append({"page": number, "file": path.name, "sha256": digest(path),
                        "width": width, "height": height})
    return results


def prepare(root):
    root = Path(root).resolve()
    pdf = compiled_pdf(root)
    sha = digest(pdf)
    # Unique PDF revision directory; old manifests are not silently changed.
    directory = scoped(root, f"visual-qa/{sha}", exists=False)
    directory.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".render-", dir=directory) as temp:
        temp = Path(temp)
        pages = render(pdf, temp)
        if digest(compiled_pdf(root)) != sha:
            raise ValueError("PDF changed while rendering")
        for row in pages:
            target = scoped(root, f"visual-qa/{sha}/{row['file']}", exists=False)
            shutil.copyfile(temp / row["file"], target)
        data = {"schema": 1, "pdf_sha256": sha, "page_count": len(pages),
                "renderer": "pdftoppm -png -scale-to 1600", "pages": pages}
        manifest = scoped(root, f"visual-qa/{sha}/manifest.json", exists=False)
        atomic_json(manifest, data)
    return manifest


def verify(root, review):
    root = Path(root).resolve()
    pdf = compiled_pdf(root)
    sha = digest(pdf)
    manifest_path = scoped(root, f"visual-qa/{sha}/manifest.json")
    manifest = load_json(manifest_path)
    if (manifest.get("schema") != 1 or manifest.get("pdf_sha256") != sha
            or review.get("schema") != 1 or review.get("pdf_sha256") != sha
            or review.get("manifest_sha256") != digest(manifest_path)):
        raise ValueError("missing or stale page review")
    nonempty(review.get("reviewer"), "human reviewer")
    if review.get("reviewed_all_pages") is not True:
        raise ValueError("all pages require explicit human review")
    # Re-render to avoid accepting a manifest or image set from another PDF.
    with tempfile.TemporaryDirectory(prefix="po-qa-") as temp:
        actual = render(pdf, Path(temp))
    if manifest.get("pages") != actual or manifest.get("page_count") != len(actual):
        raise ValueError("stored render does not match current PDF/renderer; prepare again")
    for row in actual:
        if digest(scoped(root, f"visual-qa/{sha}/{row['file']}")) != row["sha256"]:
            raise ValueError(f"page image modified: {row['page']}")
    rows = review.get("pages")
    if not isinstance(rows, list):
        raise ValueError("review pages must be a list")
    seen = set()
    expected = {row["page"]: row["sha256"] for row in actual}
    for row in rows:
        page = row.get("page")
        if type(page) is not int or page not in expected or page in seen:
            raise ValueError("duplicate or unexpected page number")
        seen.add(page)
        if row.get("sha256") != expected[page] or any(row.get(key) is not True for key in CHECKS):
            raise ValueError(f"page {page}: review incomplete, failed or stale")
    if seen != set(expected):
        raise ValueError("page review does not cover every page")
    if digest(compiled_pdf(root)) != sha:
        raise ValueError("PDF changed during review")
    return len(actual)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "verify"))
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--review", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "prepare":
            print(prepare(args.workspace))
            print("Rendered only; page-by-page human review still required.")
        else:
            if not args.review:
                raise ValueError("human-authored --review required")
            print(f"PASS: {verify(args.workspace, load_json(args.review))} page(s) have matching human review")
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.TimeoutExpired) as exc:
        print(f"BLOCK: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
