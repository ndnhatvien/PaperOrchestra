"""Offline adversarial controls for declared evidence relations, no real approvals."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
import test_v22_review

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"skills/content-refinement-agent/scripts"))
import evidence_review as er
import specialist_route as route
from integrity_io import digest

class EvidenceV24(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        f=test_v22_review.ReviewV22();f.root=self.root;self.f=f
        f.write("final/paper.tex","\\section{Intro}\nPrior work proves this result \\cite{fixture}.\n\\section{Proof}\nOriginal proof.\n")
        for p in er.dr.FINAL_SOURCES:f.write(p,"fixture")
        src=f.write("evidence/prior.txt","Primary source: independent synthetic fixture.\nfixture was reported as retracted.\n")
        f.write("evidence/check.json",'{"op":"ratio","a":"100","b":"200","expected":"0.5"}')
        self.deep=f.ledger();self.path=f.write("deep.json",json.dumps(self.deep))
        p=self.deep["plan"];cit=er.evidence_inventory(self.root,p)["citations"][0]
        self.anchor={"start":2,"end":2,"excerpt":r"Prior work proves this result \cite{fixture}."}
        self.src={"path":"evidence/prior.txt","sha256":digest(src),"start_line":1,"end_line":1,"locator":"line 1",
                  "excerpt":"Primary source: independent synthetic fixture."}
        self.data={"schema":1,"deep_sha256":digest(self.path),"paper_sha256":p["hashes"][p["paper"]],
                  "detector":"a","verifier":"b","sources":[{"id":"S","identity":"fixture","paths":["evidence/prior.txt"],
                   "citation_keys":["fixture"],"retraction":"unknown","kind":"unknown"}],
                  "claims":[{"id":"C","anchor":self.anchor,"material":True,"reason":"synthetic",
                   "citation_ids":[cit["id"]],"facets":{"support":"yes","scope":"matched","strength":"matched","attribution":"matched"},
                   "verdict":"supported","evidence":[{"source_id":"S","role":"direct","anchor":self.src,
                   "citation_id":cit["id"],"citation_key":"fixture"}]}],
                  "coverage":[{"id":s["id"],"state":"checked","reason":"fixture","claims":["C"] if s["start"]==1 else []} for s in p["segments"]]}
    def valid(self,final=False):return er.validate(self.root,"deep.json",self.data,final)
    def test_valid_final(self):self.assertEqual(self.valid(True)["issues"],[])
    def test_stale(self):
        self.data["deep_sha256"]="0"*64
        with self.assertRaises(ValueError):self.valid()
    def test_self_verifier(self):
        self.data["verifier"]="A"
        with self.assertRaises(ValueError):self.valid()
    def test_citation_omission(self):
        self.data["claims"]=[];self.data["coverage"][0]["claims"]=[]
        with self.assertRaisesRegex(ValueError,"citation occurrence"):self.valid()
    def test_same_line_unrelated_excerpt(self):
        self.data["claims"][0]["anchor"]={"start":2,"end":2,"excerpt":"Prior work proves this result"}
        with self.assertRaisesRegex(ValueError,"citation command"):self.valid()
    def test_citation_key_mismatch(self):
        self.data["claims"][0]["evidence"][0]["citation_key"]="another"
        with self.assertRaisesRegex(ValueError,"key mismatch"):self.valid()
    def test_evidence_wrong_source(self):
        self.data["claims"][0]["evidence"][0]["anchor"]["path"]="evidence/check.json"
        with self.assertRaises(ValueError):self.valid()
    def test_overstatement_blocks(self):
        c=self.data["claims"][0];c["facets"]["strength"]="weaker";c["verdict"]="overstated"
        self.assertIn("material_overstated:C",self.valid()["issues"])
        with self.assertRaisesRegex(ValueError,"draft only"):self.valid(True)
    def test_facet_forgery(self):
        self.data["claims"][0]["facets"]["support"]="unknown"
        with self.assertRaisesRegex(ValueError,"verdict"):self.valid()
    def test_conflicting_scope(self):
        c=self.data["claims"][0]["facets"];c.update(support="contradicts",scope="narrower")
        self.assertEqual(er.claim_verdict(c),"unverifiable")
    def test_preprint_warning(self):
        s=self.data["sources"][0];s.update(kind="preprint",metadata=self.src,metadata_reason="synthetic",checked_on="2025-01-01")
        self.assertIn("preprint",self.valid(True)["source_warnings"][0]["flags"])
    def test_retracted_blocks(self):
        s=self.data["sources"][0];s.update(retraction="retracted",metadata={**self.src,"start_line":2,"end_line":2,"excerpt":"fixture was reported as retracted."},
                                           metadata_reason="synthetic",checked_on="2025-01-01")
        with self.assertRaisesRegex(ValueError,"retracted_direct"):self.valid(True)
    def test_no_metadata_forgery(self):
        self.data["sources"][0]["retraction"]="not_reported"
        with self.assertRaisesRegex(ValueError,"metadata receipt"):self.valid()
    def test_unknown_not_proof(self):
        self.data["claims"][0]["facets"]["support"]="unknown";self.data["claims"][0]["verdict"]="unverifiable"
        with self.assertRaisesRegex(ValueError,"material_unverifiable"):self.valid(True)
    def test_coverage_omission(self):
        self.data["coverage"].pop()
        with self.assertRaisesRegex(ValueError,"segment coverage"):self.valid()
    def test_risk_index_nonverdict(self):
        d=er.risk_index(self.root,"final/paper.tex");self.assertTrue(any("causality" in x["tags"] for x in d["risk_lines"]))
        self.assertNotIn("verdict",d)
    def test_external_report(self):
        raw=self.f.write("evidence/report.html","<script>untrusted</script>")
        normalized={"provider":"fixture","paper_sha256":self.data["paper_sha256"],"report_sha256":digest(raw),
                    "comments":[{"id":"X","comment":"Review comment","anchor":self.anchor}]}
        r=er.import_report(self.root,"final/paper.tex","evidence/report.html",normalized)
        self.assertEqual(r["comments"][0]["state"],"unverified_external")
        raw.write_text("changed")
        with self.assertRaises(ValueError):er.import_report(self.root,"final/paper.tex","evidence/report.html",normalized)
    def test_structured_metadata_conflict(self):
        src=self.f.write("evidence/metadata.json",json.dumps({"identity":"fixture","retraction":"retracted","kind":"article","checked_on":"2025-01-01","provider":"synthetic"}))
        p=self.deep["plan"]
        self.deep["plan"]=er.dr.plan(self.root,p["paper"],p["sources"]+["evidence/metadata.json"],p["mode"],p["domain"],p["author"])
        self.path.write_text(json.dumps(self.deep));self.data["deep_sha256"]=digest(self.path)
        s=self.data["sources"][0];s.update(retraction="not_reported",kind="article",checked_on="2025-01-01",metadata_reason="synthetic",
              metadata_format="structured-v1",metadata={"path":"evidence/metadata.json","sha256":digest(src),"start_line":1,"end_line":1,
              "locator":"line 1","excerpt":'"identity": "fixture"'})
        with self.assertRaisesRegex(ValueError,"disagrees"):self.valid()
    def test_dedup_different_evidence_retained(self):
        a={"id":"a","claim_id":"C","anchor":self.anchor,"verdict":"supported","source_ids":["S"],"scope":"one"}
        b={**a,"id":"b"};c={**a,"id":"c","scope":"different"}
        self.assertEqual(er.duplicate_groups([a,b,c]),[["a","b"]])
    def test_advisory_not_gate(self):
        r=er.advisory_findings(self.root,"final/paper.tex",[{"id":"A","kind":"gap","anchor":self.anchor,"comment":"possible gap"}],[])
        self.assertEqual(r[0]["state"],"unverified_advisory")
    def test_selected_specialist(self):
        self.f.write("installed/q1-paper-reviewer/SKILL.md","q1 fixture")
        self.f.write("installed/senior-ieee-reviewer/SKILL.md","ieee fixture")
        r=route.route(self.root/"installed","style",True,selected="senior-ieee-reviewer")
        self.assertEqual([x["name"] for x in r["available"]],["senior-ieee-reviewer"])
        with self.assertRaises(ValueError):route.route(self.root/"installed","claim_source",True,selected="senior-ieee-reviewer")

if __name__=="__main__":unittest.main()
