"""V2.3 tests with synthetic files; no purported real reviewer identity."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"benchmarks/v23_audit"))
from benchmark import *
from spot_adapter import split, score, write_split
import review_pdf
import adjudicate
from integrity_io import digest
import test_v22_review
from reportlab.pdfgen import canvas
from pypdf import PdfReader

class AuditTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.root.joinpath("final").mkdir()
        self.fixture=test_v22_review.ReviewV22()
        self.fixture.root=self.root
        self.fixture.write("final/paper.tex","\\section{Intro}\nReported quantity is 80 count.\n\\section{Results}\nReported quantity is 90 count.\n")
        for p in sa.dr.FINAL_SOURCES:
            self.fixture.write(p,"fixture")
        self.fixture.write("evidence/prior.txt","Primary source: independent synthetic fixture.\n")
        self.fixture.write("evidence/check.json",'{"op":"ratio","a":"100","b":"200","expected":"0.5"}')
        self.ledger=self.fixture.ledger()
        self.path=self.fixture.write("deep.json",json.dumps(self.ledger))
        self.clean=self.audit()
    def audit(self,claims=()):
        p=self.ledger["plan"]
        coverage=[{"segment":s["id"],"state":"checked","reason":"synthetic","dimensions":sorted(sa.DIMENSIONS),
                   "claims":[c["id"] for c in claims if s["start"]<=c["anchor"]["start"]<=s["end"]]} for s in p["segments"]]
        return {"schema":1,"review_sha256":digest(self.path),"paper_sha256":p["hashes"][p["paper"]],
                "detector":"detector","verifier":"critic2","claims":list(claims),"coverage":coverage,"criticality":[],"math":[],"partitions":[]}
    def test_fixture_pass(self):
        self.assertEqual(sa.validate(self.root,self.path,self.clean,True)["blockers"],[])
    def test_missing_segment(self):
        self.clean["coverage"].pop()
        with self.assertRaises(ValueError): sa.validate(self.root,self.path,self.clean)
    def test_same_identity(self):
        self.clean["verifier"]="DETECTOR"
        with self.assertRaises(ValueError): sa.validate(self.root,self.path,self.clean)
    def test_stale_review(self):
        self.path.write_text(self.path.read_text()+" ")
        with self.assertRaises(ValueError): sa.validate(self.root,self.path,self.clean)
    def test_omitted_candidate(self):
        a=quantity("a",2,"Reported quantity is 80 count.","80")
        b=quantity("b",4,"Reported quantity is 90 count.","90")
        with self.assertRaisesRegex(ValueError,"candidate omitted"): sa.validate(self.root,self.path,self.audit([a,b]))
    def test_candidate_blocks_even_p2(self):
        a=quantity("a",2,"Reported quantity is 80 count.","80")
        b=quantity("b",4,"Reported quantity is 90 count.","90")
        f=self.fixture.finding();f.update(priority="P2",anchor=a["anchor"])
        self.ledger["findings"]=[f]
        self.path.write_text(json.dumps(self.ledger))
        audit=self.audit([a,b])
        audit["criticality"]=[{"candidate":"cross:a:b","by":"critic2","reason":"contradiction","anchor":a["anchor"],"finding":"F1"}]
        self.assertEqual(sa.validate(self.root,self.path,audit)["blockers"],["cross:a:b"])
        with self.assertRaisesRegex(ValueError,"draft only"): sa.validate(self.root,self.path,audit,True)
    def test_wrong_quantity(self):
        a=quantity("a",2,"Reported quantity is 80 count.","99")
        with self.assertRaises(ValueError): sa.validate(self.root,self.path,self.audit([a]))
    def test_benchmark(self): self.assertEqual(run()["passed"],run()["total"])
    def test_invalid_ast(self):
        for v in [{"const":"__import__('os')"},{"op":"pow","args":[X,100]},{"op":"div","args":[X,X]}]:
            with self.assertRaises(ValueError): evaluate(spec(v,X))
    def test_invalid_domain(self):
        with self.assertRaises(ValueError): evaluate(spec(X,X,("3",)))
    def test_pdf(self):
        src=self.root/"paper.pdf"
        c=canvas.Canvas(str(src));c.drawString(80,700,"Exact test evidence is on physical page one.");c.showPage()
        c.drawString(80,700,"Unrelated second page.");c.save()
        n={"schema":1,"pdf_sha256":digest(src),"notes":[{"id":"F1","page":1,"excerpt":"Exact test evidence","note":"Check claim"}]}
        receipt=review_pdf.annotate(self.root,"paper.pdf",n,"annotated.pdf","notes.json")
        self.assertEqual(digest(src),receipt["source_sha256"])
        self.assertEqual(len(PdfReader(self.root/"annotated.pdf").pages[0]["/Annots"]),1)
        with self.assertRaises(ValueError): review_pdf.annotate(self.root,"paper.pdf",n,"annotated.pdf","new.json")
        n["notes"][0]["page"]=2
        with self.assertRaises(ValueError): review_pdf.annotate(self.root,"paper.pdf",n,"wrong.pdf","wrong.json")
    def test_disagreement(self):
        a={"model":"A","paper_sha256":self.clean["paper_sha256"],"findings":[{"id":"F","verdict":"confirmed","reason":"test","anchor":anchor(2,"Reported quantity is 80 count.")}]}
        b=copy.deepcopy(a);b["model"]="B";b["findings"][0]["verdict"]="refuted"
        self.assertEqual(adjudicate.compare(self.root,self.ledger["plan"],a,b)["results"][0]["disposition"],"inconclusive")
    def test_spot_split_and_score(self):
        row={"doi/arxiv_id":"test","paper_content":[{"type":"text","text":"test"},{"type":"image_url","image_url":{"url":"data:image/png;base64,test"}}],
             "error_location":"section A","error_annotation":"gold secret","error_category":"test","error_severity":"high"}
        p,g=split([row]);self.assertNotIn("gold secret",json.dumps(p));self.assertEqual(p[0]["image_blocks"],1)
        with self.assertRaises(ValueError): split([row,row])
        prediction={"prediction_id":"1","paper_id":p[0]["paper_id"]}
        match={"gold_id":g[0]["gold_id"],"prediction_id":"1","adjudicator":"independent","reason":"same issue"}
        self.assertEqual(score([p[0]["paper_id"]],g,[prediction],[match])["f1"],1)
        with self.assertRaises(ValueError): score([p[0]["paper_id"]],g,[prediction],[match,match])
        with self.assertRaises(ValueError): write_split([row],self.root/"a",self.root/"a/b","test","test")

if __name__=="__main__":
    unittest.main()
