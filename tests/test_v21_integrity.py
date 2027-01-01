"""Adversarial regression tests for the V2.1 local integrity contracts."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/paper-orchestra/scripts"))
import integrity_io as io
import workflow_state as state
import source_evidence_gate as evidence
import pdf_qa


class IntegrityV21(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.root = Path(self.t.name)

    def write(self, name, text):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def chain(self, through):
        for stage in state.DEPENDENCIES:
            inputs = sorted(state.REQUIRED_INPUTS.get(stage, set()))
            outputs = sorted(state.REQUIRED_OUTPUTS[stage])
            for path in inputs + outputs:
                self.write(path, stage)
            state.record(self.root, stage, inputs, outputs)
            if stage == through:
                break

    def test_chain_current(self):
        self.chain("final")
        self.assertTrue(all(v["status"] == "CURRENT" for v in state.status(self.root).values()))
        state.verify(self.root, "final")

    def test_ancestor_invalidates_descendants(self):
        self.chain("final")
        self.write("inputs/idea.md", "changed")
        with self.assertRaisesRegex(ValueError, "stale inputs"):
            state.verify(self.root, "final")
        self.assertEqual(state.status(self.root)["draft"]["status"], "BLOCKED")

    def test_parent_re_record_invalidates_even_if_artifact_unchanged(self):
        self.chain("final")
        extra = self.write("extra.md", "new context")
        state.record(self.root, "outline", ["extra.md"], ["outline.json"])
        self.assertTrue(extra.is_file())
        with self.assertRaisesRegex(ValueError, "dependency receipt changed"):
            state.verify(self.root, "final")

    def test_missing_parent_and_required_output_fail(self):
        with self.assertRaises(ValueError):
            state.record(self.root, "outline", [], [])
        self.chain("inputs")
        with self.assertRaises(ValueError):
            state.record(self.root, "outline", [], [])

    def test_optional_plot_is_explicit_and_stale_when_media_added(self):
        self.chain("outline")
        state.record(self.root, "plotting", [], [], "No figures planned")
        self.assertEqual(state.status(self.root)["plotting"]["status"], "SKIPPED")
        self.write("figures/new.png", "test")
        with self.assertRaises(ValueError):
            state.verify(self.root, "plotting")

    def test_plot_requires_all_media_and_reconcile_input(self):
        self.chain("literature")
        self.write("figures/x.png", "image")
        with self.assertRaises(ValueError):
            state.verify(self.root, "plotting")
        state.record(self.root, "plotting", [], ["figures/captions.json", "figures/x.png"])
        self.write("outline_reconciled.json", "outline")
        self.write("drafts/paper.tex", "draft")
        with self.assertRaises(ValueError):
            state.record(self.root, "draft", [], ["drafts/paper.tex"])

    def test_symlink_and_traversal_rejected(self):
        self.write("inside", "test")
        (self.root / "link").symlink_to(self.root / "inside")
        for path in ("link", "../outside", "a/../inside", "inside/"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                io.scoped(self.root, path)

    def evidence_fixture(self):
        self.write("final/paper.tex", r"Our accuracy is 87.4\%. Prior method \cite{a}." + "\n"
                   + r"Another finding \cite{a}. % \cite{fake}" + "\n")
        self.write("final/refs.bib", "@article{a, title={Fixture}}")
        self.write("citation_pool.json", json.dumps({"papers": [{"bibtex_key": "a"}]}))
        self.write("inputs/experimental_log.md", "Accuracy is 87.4%.")
        primary = self.write("evidence/paper-a.txt", "Page 4\nPrior method uses a synthetic fixture.\n")
        inv = evidence.inventory(self.root)
        base_anchor = {"path": "evidence/paper-a.txt", "sha256": io.digest(primary),
                       "start_line": 2, "end_line": 2, "locator": "page 4, paragraph 1",
                       "excerpt": "Prior method uses a synthetic fixture."}
        claim_anchor = {"path": "inputs/experimental_log.md",
                        "sha256": io.digest(self.root/"inputs/experimental_log.md"),
                        "start_line": 1, "end_line": 1, "locator": "line 1",
                        "excerpt": "Accuracy is 87.4%."}
        return {"schema": 1, "hashes": inv["hashes"], "reviewer": "Synthetic fixture only",
                "reviewed_all_claims_and_citations": True,
                "citations": [{"id": r["id"], "key": r["key"], "status": "supported",
                               "reason": "synthetic test", "source_identity": "fixture-a",
                               "anchors": [copy.deepcopy(base_anchor)]} for r in inv["citations"]],
                "claims": [{"id": r["id"], "status": "supported", "reason": "fixture",
                            "anchors": [copy.deepcopy(claim_anchor)]} for r in inv["claims"]]}

    def test_evidence_each_occurrence(self):
        review = self.evidence_fixture()
        self.assertEqual(evidence.verify(self.root, review), {"citations": 2, "claims": 1})
        review["citations"].pop()
        with self.assertRaisesRegex(ValueError, "incomplete coverage"):
            evidence.verify(self.root, review)

    def test_evidence_wrong_page_excerpt_and_stale_source(self):
        review = self.evidence_fixture()
        bad = copy.deepcopy(review)
        bad["citations"][0]["anchors"][0]["start_line"] = 1
        bad["citations"][0]["anchors"][0]["end_line"] = 1
        with self.assertRaisesRegex(ValueError, "excerpt not found"):
            evidence.verify(self.root, bad)
        self.write("evidence/paper-a.txt", "Different paper")
        with self.assertRaisesRegex(ValueError, "stale source"):
            evidence.verify(self.root, review)

    def test_evidence_no_semantic_auto_pass(self):
        review = self.evidence_fixture()
        review["citations"][0]["status"] = "partial"
        with self.assertRaisesRegex(ValueError, "unresolved human"):
            evidence.verify(self.root, review)

    def test_evidence_changed_manuscript(self):
        review = self.evidence_fixture()
        self.write("final/paper.tex", "new")
        with self.assertRaisesRegex(ValueError, "stale human"):
            evidence.verify(self.root, review)

    def test_evidence_identity_and_outside_scope(self):
        review = self.evidence_fixture()
        review["citations"][0]["anchors"][0]["path"] = "final/paper.tex"
        with self.assertRaises(ValueError):
            evidence.verify(self.root, review)

    def test_repeated_key_cannot_silently_change_primary_identity(self):
        review = self.evidence_fixture()
        review["citations"][1]["source_identity"] = "different-paper"
        with self.assertRaisesRegex(ValueError, "inconsistent primary-source identity"):
            evidence.verify(self.root, review)

    def test_pdf_qa_missing_strict_compile(self):
        self.write("final/paper.pdf", "fake")
        self.write("final/compilation_status.json", '{"status":"draft"}')
        with self.assertRaisesRegex(ValueError, "strict compilation"):
            pdf_qa.prepare(self.root)

    def test_pdf_page_review_contract_with_mock_renderer(self):
        for path in ("paper.tex", "paper.pdf", "refs.bib"):
            self.write("final/" + path, path)
        hashes = {n: io.digest(self.root / "final" / n)
                  for n in ("paper.tex", "paper.pdf", "refs.bib")}
        self.write("final/compilation_status.json", json.dumps({"status": "compiled", "hashes": hashes}))

        def render(_pdf, folder):
            rows = []
            for page in (1, 2):
                p = folder / f"page-{page}.png"
                p.write_text(f"fixture-{page}")
                rows.append({"page": page, "file": p.name, "sha256": io.digest(p),
                             "width": 10, "height": 10})
            return rows

        with patch.object(pdf_qa, "render", side_effect=render):
            manifest = pdf_qa.prepare(self.root)
            data = io.load_json(manifest)
            review = {"schema": 1, "pdf_sha256": hashes["paper.pdf"],
                      "manifest_sha256": io.digest(manifest),
                      "reviewer": "Synthetic fixture only", "reviewed_all_pages": True,
                      "pages": [{"page": r["page"], "sha256": r["sha256"],
                                 **{key: True for key in pdf_qa.CHECKS}} for r in data["pages"]]}
            self.assertEqual(pdf_qa.verify(self.root, review), 2)
            bad = copy.deepcopy(review)
            bad["pages"].pop()
            with self.assertRaisesRegex(ValueError, "every page"):
                pdf_qa.verify(self.root, bad)
            bad = copy.deepcopy(review)
            bad["pages"][0]["no_clipping_overlap"] = "true"
            with self.assertRaises(ValueError):
                pdf_qa.verify(self.root, bad)
            (manifest.parent/"page-1.png").write_text("tampered")
            with self.assertRaisesRegex(ValueError, "page image modified"):
                pdf_qa.verify(self.root, review)


if __name__ == "__main__":
    unittest.main()
