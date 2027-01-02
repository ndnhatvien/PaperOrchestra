"""Real TeX + Poppler end-to-end synthetic gate; no model or actual author approval."""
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
        state.record(ws, "refinement", [], ["final/paper.tex"])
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
        state.record(ws, "final", [], sorted(state.REQUIRED_OUTPUTS["final"]))
        run("workflow_state.py", "verify", "--workspace", ws, "--stage", "final")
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
                "--visual-review", visual)
        observations = []

        def paired(case, expected):
            result = run("final_gate.py", *args, expected=expected)
            row = {"case": case, "expected_exit": expected, "candidate_exit": result.returncode}
            if cfg.baseline_root:
                old = cfg.baseline_root / "skills/paper-orchestra/scripts/final_gate.py"
                previous = subprocess.run([sys.executable, str(old), "--workspace", str(ws),
                                          "--review", str(review)], capture_output=True,
                                          text=True, timeout=180)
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
        result = {"scope": "paired synthetic gate behavior, not LLM quality or author approval",
                  "pdf_mode": "reportlab_fixture" if cfg.fixture_pdf else "real_tex",
                  "cases": observations}
        if cfg.out:
            cfg.out.write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
        print(json.dumps(result, indent=2))
        print("PASS: actual 2-page PDF/Poppler and gate controls; compilation scope recorded above.")


if __name__ == "__main__":
    main()
