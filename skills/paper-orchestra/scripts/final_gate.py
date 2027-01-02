#!/usr/bin/env python3
"""Fail-closed final integrity gate for a compiled manuscript (human approval separate)."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

SKILLS = Path(__file__).resolve().parents[2]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workspace", required=True, type=Path)
    p.add_argument("--review", required=True, type=Path, help="Human-authored claim evidence review")
    p.add_argument("--source-review", required=True, type=Path,
                   help="Human-authored local source-anchor review")
    p.add_argument("--visual-review", required=True, type=Path,
                   help="Human-authored review of every rendered PDF page")
    p.add_argument("--deep-review", required=True, type=Path, help="Fresh V2.2 scientific review ledger")
    p.add_argument("--audit", required=True, type=Path, help="Fresh V2.3 scientific audit ledger")
    p.add_argument("--evidence-review", required=True, type=Path, help="Fresh V2.4 evidence-aware review ledger")
    a = p.parse_args()
    ws = a.workspace.resolve()
    final = ws / "final"
    paper, bib, pool = final/"paper.tex", final/"refs.bib", ws/"citation_pool.json"
    try:
        from workflow_state import verify as verify_run
        verify_run(ws, "final")
        if a.deep_review.resolve() != ws / "refinement/deep-review.json":
            raise ValueError("deep review must be the receipt-bound refinement/deep-review.json")
        if a.audit.resolve() != ws / "refinement/scientific-audit.json":
            raise ValueError("audit must be receipt-bound refinement/scientific-audit.json")
        if a.evidence_review.resolve() != ws / "refinement/evidence-review.json":
            raise ValueError("evidence review must be receipt-bound refinement/evidence-review.json")
        status = json.loads((final/"compilation_status.json").read_text(encoding="utf-8"))
        if status.get("status") != "compiled":
            raise ValueError("fresh strict compilation required")
        hashes = status.get("hashes", {})
        if not {"paper.tex","paper.pdf","refs.bib"} <= set(hashes):
            raise ValueError("compile status lacks required artifact hashes")
        for name, digest in hashes.items():
            artifact = final / name
            if not artifact.resolve().is_relative_to(final) or not artifact.is_file() or digest != hashlib.sha256(artifact.read_bytes()).hexdigest():
                raise ValueError(f"stale compilation artifact: {name}")
            if name.startswith("figures/") and digest != hashlib.sha256((ws/name).read_bytes()).hexdigest():
                raise ValueError(f"figure changed since compilation: {name}")
        if bib.read_bytes() != (ws/"refs.bib").read_bytes():
            raise ValueError("staged bibliography differs from current verified bibliography")
        sys.path.insert(0, str(SKILLS/"shared"))
        from tex_citations import BIB_KEY_RE
        keys = BIB_KEY_RE.findall(bib.read_text(encoding="utf-8"))
        pool_keys = [p["bibtex_key"] for p in json.loads(pool.read_text(encoding="utf-8"))["papers"]]
        if len(set(keys)) != len(keys) or set(keys) != set(pool_keys) or len(set(pool_keys)) != len(pool_keys):
            raise ValueError("bibliography and verified pool keys differ or contain duplicates")
    except (OSError, ValueError, TypeError, AttributeError, KeyError) as exc:
        print(f"BLOCK: {exc}", file=sys.stderr)
        return 1
    gates = [
        ("content-refinement-agent/scripts/evidence_review.py", "verify", "--workspace", ws, "--deep-review", "refinement/deep-review.json", "--evidence-review", "refinement/evidence-review.json", "--final"),
        ("content-refinement-agent/scripts/scientific_audit.py", "--workspace", ws, "--deep-review", a.deep_review, "--audit", a.audit, "--final"),
        ("content-refinement-agent/scripts/deep_review.py", "verify", "--workspace", ws, "--ledger", a.deep_review, "--final"),
        ("literature-review-agent/scripts/validate_pool.py", "--pool", pool, "--final"),
        ("literature-review-agent/scripts/citation_coverage.py", "--tex", paper, "--pool", pool),
        ("section-writing-agent/scripts/orphan_cite_gate.py", paper, bib),
        ("section-writing-agent/scripts/latex_sanity.py", paper),
        ("section-writing-agent/scripts/math_sanity.py", paper),
        ("section-writing-agent/scripts/table_lint.py", paper),
        ("paper-orchestra/scripts/anti_leakage_check.py", paper),
        ("paper-orchestra/scripts/claim_evidence_gate.py", "--paper", paper, "--log", ws/"inputs/experimental_log.md",
         "--out", ws/"final_claim_evidence_report.json", "--strict", "--review", a.review),
        ("paper-orchestra/scripts/source_evidence_gate.py", "verify", "--workspace", ws,
         "--review", a.source_review),
        ("paper-orchestra/scripts/pdf_qa.py", "verify", "--workspace", ws,
         "--review", a.visual_review),
    ]
    if r"\includegraphics" in paper.read_text(encoding="utf-8") and not (ws/"figures/captions.json").is_file():
        print("BLOCK: figure references require captions.json", file=sys.stderr)
        return 1
    if (ws/"figures/captions.json").is_file():
        gates.append(("plotting-agent/scripts/figure_lint.py","--figures",ws/"figures","--paper",paper))
    for gate, *args in gates:
        if subprocess.run([sys.executable, str(SKILLS/gate), *map(str, args)], check=False).returncode:
            print(f"BLOCK: {gate} failed", file=sys.stderr)
            return 1
    print("PASS: chained receipts, evidence review, scientific audit, deep review ledger, final integrity, local evidence and human page review match. Venue compliance and submission remain human responsibilities.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
