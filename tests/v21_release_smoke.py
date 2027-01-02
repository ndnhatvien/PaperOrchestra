"""Real TeX + Poppler end-to-end synthetic V2.1/V2.2 gate; no model or actual author approval."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/paper-orchestra/scripts"
sys.path.insert(0, str(SCRIPTS))
from integrity_io import digest, load_json
import workflow_state as state
import source_evidence_gate as evidence
import pdf_qa
sys.path.insert(0, str(ROOT / "skills/content-refinement-agent/scripts"))
import deep_review
import scientific_audit
import evidence_review
from reportlab.pdfgen import canvas


def run(name, *args, expected=0):
    result = subprocess.run([sys.executable, str(SCRIPTS/name), *map(str, args)],
                            capture_output=True, text=True, timeout=180)
    if result.returncode != expected:
        raise AssertionError(f"{name} expected {expected}, got {result.returncode}:\n{result.stdout}\n{result.stderr}")
    print(f"{name}: exit {result.returncode} (expected {expected})")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture-pdf", action="store_true",
                        help="Local gate test only: ReportLab PDF and synthetic compile receipt, not TeX verification")
    parser.add_argument("--baseline-root", type=Path,
                        help="Optional V2 checkout for paired synthetic negative-control benchmark")
    parser.add_argument("--out", type=Path, help="Write paired benchmark observations as JSON")
    cfg = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        ws = Path(temp)

        def write(name, data):
            p = ws / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(data, encoding="utf-8")
            return p

        def store(name, data):
            return write(name, json.dumps(data))

        for name in state.REQUIRED_INPUTS["inputs"]:
            write(name, "Synthetic data")
        write("tex_profile.json", "{}")
        state.record(ws, "inputs", sorted(state.REQUIRED_INPUTS["inputs"]), ["tex_profile.json"])
        write("outline.json", "{}")
        state.record(ws, "outline", [], ["outline.json"])
        state.record(ws, "plotting", [], [], "Synthetic paper has no figures")
        write("refs.bib", "@article{fixture, author={Fixture, Test}, title={Synthetic source}, journal={Test Journal}, year={2025}}\n")
        store("citation_pool.json", {"papers": [{"bibtex_key": "fixture", "title": "Synthetic source",
               "year": 2025, "authors": [{"name": "Test Fixture"}], "abstract": "Synthetic fixture",
               "venue": "Test Journal", "paperId": "fixture",
               "primary_source_review": {"verified": True, "source": "synthetic test",
                                         "reviewer": "fixture", "locator": "page 1"}}],
               "min_cite_paper_count": 1})
        write("drafts/intro_relwork.tex", r"Prior results use a fixture \cite{fixture}.")
        state.record(ws, "literature", [], sorted(state.REQUIRED_OUTPUTS["literature"]))
        tex = (r"\documentclass{article}\begin{document}\section{Introduction}"
               r"Prior results use a fixture \cite{fixture}.\newpage"
               r"\section{Conclusion}This is a synthetic test.\bibliographystyle{plain}"
               r"\bibliography{refs}\end{document}")
        write("drafts/paper.tex", tex)
        state.record(ws, "draft", [], ["drafts/paper.tex"])
        write("final/paper.tex", tex)
        if cfg.fixture_pdf:
            # Exercise real Poppler and all gates without claiming a TeX run.
            print("FIXTURE MODE: ReportLab PDF, synthetic compilation receipt; TeX NOT_VERIFIED")
            path = ws/"final/paper.pdf"
            fixture = canvas.Canvas(str(path))
            fixture.drawString(72, 700, "Synthetic introduction and citation.")
            fixture.showPage()
            fixture.drawString(72, 700, "Synthetic conclusion.")
            fixture.save()
            write("final/refs.bib", (ws/"refs.bib").read_text())
            store("final/compilation_status.json", {"status": "compiled",
                  "fixture_only": True, "hashes": {name: digest(ws/"final"/name)
                   for name in ("paper.tex", "paper.pdf", "refs.bib")}})
        else:
            run("compile_paper.py", "--workspace", ws)
        inv = evidence.inventory(ws)
        assert len(inv["citations"]) == 1 and not inv["claims"]
        source = ws / "evidence/fixture.pdf"
        source.parent.mkdir()
        paper = canvas.Canvas(str(source))
        paper.drawString(72, 700, "Prior results use a fixture.")
        paper.showPage()
        paper.drawString(72, 700, "Second page deliberately contains unrelated text.")
        paper.save()
        anchor = {"path": "evidence/fixture.pdf", "sha256": digest(source),
                  "page": 1, "locator": "PDF page 1", "excerpt": "Prior results use a fixture."}
        row = {"id": inv["citations"][0]["id"], "key": "fixture", "status": "supported",
               "reason": "synthetic fixture only", "source_identity": "fixture", "anchors": [anchor]}
        # Synthetic review controls only; no actual LLM/human review. The local
        # fictional primary source stands in for a search result in this test.
        sources = sorted(deep_review.FINAL_SOURCES | {"evidence/fixture.pdf"})
        plan = deep_review.plan(ws, "final/paper.tex", sources, "standard", "general", "fixture-author")
        coverage = []
        for task in plan["tasks"]:
            c = {"task": task["id"], "critic": "fixture-critic", "checked_by": "fixture-verifier",
                 "state": "checked", "reason": "synthetic coverage", "audit_reason": "synthetic audit"}
            if task["role"] in ("novelty", "baseline"):
                c.update(scope="external", search_log=[{"query": "fictional search fixture",
                    "cutoff": "2026-01-01", "result": "found", "source_id": "fixture", "published":"2025-01-01", "comparison":"comparable", "conditions":"synthetic", "anchor": anchor.copy()}])
            coverage.append(c)
        ledger = {"schema": 1, "plan": plan, "coverage": coverage, "findings": [],
                  "meta_reviewer": "fixture-meta", "meta_summary": "synthetic-only test"}
        deep_path = store("refinement/deep-review.json", ledger)
        audit = {"schema":1,"review_sha256":digest(deep_path),"paper_sha256":plan["hashes"][plan["paper"]],
                 "detector":"fixture-detector","verifier":"fixture-criticality",
                 "claims":[],"partitions":[],"math":[],"criticality":[],
                 "coverage":[{"segment":seg["id"],"dimensions":sorted(scientific_audit.DIMENSIONS),
                              "state":"checked","reason":"synthetic only","claims":[]} for seg in plan["segments"]]}
        audit_path = store("refinement/scientific-audit.json", audit)
        ev = {"schema":1,"deep_sha256":digest(deep_path),"paper_sha256":plan["hashes"][plan["paper"]],
              "detector":"fixture-claim-detector","verifier":"fixture-claim-verifier",
              "sources":[{"id":"source1","identity":"fixture","paths":["evidence/fixture.pdf"],"citation_keys":["fixture"],
                          "retraction":"unknown","kind":"unknown"}],
              "claims":[{"id":"claim1","anchor":{"start":1,"end":1,"excerpt":r"Prior results use a fixture \cite{fixture}."},
                         "material":True,"reason":"synthetic only","citation_ids":[inv["citations"][0]["id"]],
                         "facets":{"support":"yes","scope":"matched","strength":"matched","attribution":"matched"},
                         "verdict":"supported","evidence":[{"source_id":"source1","role":"direct","anchor":anchor.copy(),
                         "citation_id":inv["citations"][0]["id"],"citation_key":"fixture"}]}],
              "coverage":[{"id":seg["id"],"state":"checked","reason":"synthetic only",
                           "claims":["claim1"] if seg["start"]==1 else []} for seg in plan["segments"]]}
        ev_path = store("refinement/evidence-review.json", ev)
        state.record(ws, "refinement", [], sorted(state.REQUIRED_OUTPUTS["refinement"]))
        state.record(ws, "final", [], sorted(state.REQUIRED_OUTPUTS["final"]))
        run("workflow_state.py", "verify", "--workspace", ws, "--stage", "final")
        reviewer = "Synthetic test fixture; NOT author approval"
        source_review = {"schema": 1, "hashes": inv["hashes"], "reviewer": reviewer,
                         "reviewed_all_claims_and_citations": True, "claims": [], "citations": [row]}
        source_path = store("source-review.json", source_review)
        run("source_evidence_gate.py", "verify", "--workspace", ws, "--review", source_path)
        anchor["page"] = 2
        store("source-review.json", source_review)
        run("source_evidence_gate.py", "verify", "--workspace", ws, "--review", source_path, expected=1)
        anchor["page"] = 1
        store("source-review.json", source_review)
        review = store("claim-review.json", {"paper_sha256": digest(ws/"final/paper.tex"),
                       "log_sha256": digest(ws/"inputs/experimental_log.md"), "reviewer": reviewer,
                       "reviewed_all_claims": True, "claims": []})
        manifest = pdf_qa.prepare(ws)
        data = load_json(manifest)
        assert data["page_count"] == 2
        vis = {"schema": 1, "pdf_sha256": data["pdf_sha256"],
               "manifest_sha256": digest(manifest), "reviewer": reviewer, "reviewed_all_pages": True,
               "pages": [{"page": p["page"], "sha256": p["sha256"],
                          **{k: True for k in pdf_qa.CHECKS}} for p in data["pages"]]}
        visual = store("visual-review.json", vis)
        args = ("--workspace", ws, "--review", review, "--source-review", source_path,
                "--visual-review", visual, "--deep-review", deep_path, "--audit", audit_path, "--evidence-review", ev_path)
        observations = []

        def paired(case, expected):
            result = run("final_gate.py", *args, expected=expected)
            row = {"case": case, "expected_exit": expected, "candidate_exit": result.returncode}
            if cfg.baseline_root:
                old = cfg.baseline_root / "skills/paper-orchestra/scripts/final_gate.py"
                old_args = [sys.executable, str(old), "--workspace", str(ws), "--review", str(review)]
                if "--source-review" in old.read_text():
                    old_args += ["--source-review", str(source_path), "--visual-review", str(visual)]
                if "--deep-review" in old.read_text():
                    old_args += ["--deep-review", str(deep_path)]
                if "--audit" in old.read_text():
                    old_args += ["--audit", str(audit_path)]
                if "--evidence-review" in old.read_text():
                    old_args += ["--evidence-review", str(ev_path)]
                previous = subprocess.run(old_args, capture_output=True, text=True, timeout=180)
                row["baseline_exit"] = previous.returncode
            observations.append(row)

        paired("valid_fixture", 0)
        anchor["page"] = 2
        store("source-review.json", source_review)
        paired("wrong_source_pdf_page", 1)
        anchor["page"] = 1
        citation = source_review["citations"].pop()
        store("source-review.json", source_review)
        paired("omitted_citation_occurrence", 1)
        source_review["citations"].append(citation)
        store("source-review.json", source_review)
        missing = vis["pages"].pop()
        store("visual-review.json", vis)
        paired("missing_visual_page", 1)
        vis["pages"].append(missing)
        vis["pages"][0]["no_clipping_overlap"] = False
        store("visual-review.json", vis)
        paired("failed_visual_check", 1)
        vis["pages"][0]["no_clipping_overlap"] = True
        store("visual-review.json", vis)
        image = manifest.parent / data["pages"][0]["file"]
        saved = image.read_bytes()
        image.write_bytes(b"tampered fixture")
        paired("modified_page_image", 1)
        image.write_bytes(saved)
        write("inputs/idea.md", "changed after approval")
        paired("stale_ancestor", 1)
        write("inputs/idea.md", "Synthetic data")
        write("final/paper.tex", "modified manuscript")
        paired("stale_manuscript", 1)
        write("final/paper.tex", tex)

        def deep_case(name, altered, expected=1):
            # Fresh receipts isolate semantic contract failure from stale hash failure.
            store("refinement/deep-review.json", altered)
            store("refinement/scientific-audit.json", {**audit,"review_sha256":digest(deep_path)})
            store("refinement/evidence-review.json", {**ev,"deep_sha256":digest(deep_path)})
            state.record(ws, "refinement", [], sorted(state.REQUIRED_OUTPUTS["refinement"]))
            state.record(ws, "final", [], sorted(state.REQUIRED_OUTPUTS["final"]))
            paired(name, expected)
            store("refinement/deep-review.json", ledger)
            store("refinement/scientific-audit.json", audit)
            store("refinement/evidence-review.json", ev)
            state.record(ws, "refinement", [], sorted(state.REQUIRED_OUTPUTS["refinement"]))
            state.record(ws, "final", [], sorted(state.REQUIRED_OUTPUTS["final"]))

        import copy
        altered = copy.deepcopy(ledger)
        altered["coverage"].pop()
        deep_case("deep_review_missing_coverage", altered)
        altered = copy.deepcopy(ledger)
        altered["meta_reviewer"] = "fixture-critic"
        deep_case("deep_review_self_meta", altered)
        altered = copy.deepcopy(ledger)
        target = next(c for c in altered["coverage"] if c["task"] == "ALL:novelty")
        target["search_log"] = [{"query": "synthetic", "cutoff": "2025-12-31", "result": "empty"}]
        deep_case("deep_review_empty_search", altered)
        altered = copy.deepcopy(ledger)
        altered["findings"] = [{"id":"F1", "task":"S001:claim_logic", "priority":"P0",
            "issue":"Synthetic standing critical", "consequence":"invalid fixture result", "repair":"fix",
            "anchor":{"start":1,"end":1,"excerpt":"Prior results use a fixture"},
            "status":"open","verification":{"by":"fixture-verifier","verdict":"confirmed",
            "reason":"synthetic test","sources":[],"checks":[]}}]
        altered["overall_score"] = 100
        deep_case("deep_review_p0_score_override", altered)
        def audit_case(name, altered):
            store("refinement/scientific-audit.json", altered)
            state.record(ws, "refinement", [], sorted(state.REQUIRED_OUTPUTS["refinement"]))
            state.record(ws, "final", [], sorted(state.REQUIRED_OUTPUTS["final"]))
            paired(name, 1)
            store("refinement/scientific-audit.json", audit)
            state.record(ws, "refinement", [], sorted(state.REQUIRED_OUTPUTS["refinement"]))
            state.record(ws, "final", [], sorted(state.REQUIRED_OUTPUTS["final"]))

        altered = copy.deepcopy(audit)
        altered["coverage"].pop()
        audit_case("scientific_audit_omitted_segment", altered)
        altered = copy.deepcopy(audit)
        altered["verifier"] = altered["detector"]
        audit_case("scientific_audit_self_verification", altered)
        altered = copy.deepcopy(audit)
        altered["review_sha256"] = "0"*64
        audit_case("scientific_audit_stale_review", altered)
        def evidence_case(name, altered):
            store("refinement/evidence-review.json", altered)
            state.record(ws, "refinement", [], sorted(state.REQUIRED_OUTPUTS["refinement"]))
            state.record(ws, "final", [], sorted(state.REQUIRED_OUTPUTS["final"]))
            paired(name, 1)
            store("refinement/evidence-review.json", ev)
            state.record(ws, "refinement", [], sorted(state.REQUIRED_OUTPUTS["refinement"]))
            state.record(ws, "final", [], sorted(state.REQUIRED_OUTPUTS["final"]))

        altered = copy.deepcopy(ev)
        altered["claims"][0]["facets"]["strength"] = "weaker"
        altered["claims"][0]["verdict"] = "overstated"
        evidence_case("claim_overstatement", altered)
        altered = copy.deepcopy(ev)
        altered["claims"][0]["citation_ids"] = []
        altered["claims"][0]["evidence"][0].pop("citation_id")
        evidence_case("unreviewed_citation_occurrence", altered)
        altered = copy.deepcopy(ev)
        altered["deep_sha256"] = "0"*64
        evidence_case("stale_evidence_review", altered)
        altered = copy.deepcopy(ev)
        altered["verifier"] = altered["detector"]
        evidence_case("evidence_self_verification", altered)
        result = {"scope": "paired synthetic gate behavior, not LLM quality or author approval",
                  "pdf_mode": "reportlab_fixture" if cfg.fixture_pdf else "real_tex",
                  "cases": observations}
        if cfg.out:
            cfg.out.write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
        print(json.dumps(result, indent=2))
        print("PASS: actual 2-page PDF/Poppler and gate controls; compilation scope recorded above.")


if __name__ == "__main__":
    main()
