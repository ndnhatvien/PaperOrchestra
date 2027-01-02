"""Offline adversarial controls for V2.2; no model or real scientific approval."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"skills/content-refinement-agent/scripts"))
import deep_review as dr
import review_checks as rc
import specialist_route as sr
from integrity_io import digest


class ReviewV22(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.write("final/paper.tex","\\section{Intro}\nThis method is a synthetic fixture.\n\\section{Proof}\nThe theorem follows from evidence.\n")
        for path in dr.FINAL_SOURCES:
            self.write(path,"fixture")
        self.write("evidence/prior.txt","Primary source: independent synthetic fixture.\n")
        self.write("evidence/check.json",json.dumps({"op":"ratio","a":"100","b":"200","expected":"0.5"}))

    def write(self,name,content):
        p=self.root/name
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(content)
        return p

    def ledger(self,paper="final/paper.tex",mode="standard"):
        p=dr.plan(self.root,paper,sorted(dr.FINAL_SOURCES|{"evidence/prior.txt","evidence/check.json"}),mode,"general","author")
        source={"path":"evidence/prior.txt","sha256":digest(self.root/"evidence/prior.txt"),
                "start_line":1,"end_line":1,"locator":"line 1","excerpt":"Primary source: independent synthetic fixture."}
        coverage=[]
        for t in p["tasks"]:
            row={"task":t["id"],"critic":"critic","checked_by":"verifier","state":"checked",
                 "reason":"synthetic coverage", "audit_reason":"synthetic independent coverage"}
            if t["role"] in ("baseline","novelty"):
                row.update(scope="external",search_log=[{"query":"synthetic", "cutoff":"2025-12-31",
                    "result":"found","source_id":"fixture", "published":"2025-01-01", "comparison":"comparable","conditions":"synthetic", "anchor":source.copy()}])
            coverage.append(row)
        return {"schema":1,"plan":p,"coverage":coverage,"findings":[],
                "meta_reviewer":"meta","meta_summary":"Synthetic only"}

    def finding(self):
        return {"id":"F1","task":"S001:claim_logic","priority":"P0",
                "issue":"Defect in claim","consequence":"Invalid result","repair":"Correct claim",
                "anchor":{"start":2,"end":2,"excerpt":"This method is a synthetic fixture."},
                "status":"open","verification":{"by":"verifier","verdict":"confirmed","reason":"Synthetic check",
                "sources":[],"checks":[]}}

    def test_plan_complete(self):
        p=self.ledger()["plan"]
        self.assertEqual([r["start"] for r in p["segments"]],[1,3])
        self.assertEqual(p["segments"][-1]["end"],4)
        self.assertTrue(any(t["role"]=="math" and t["budget"]=="high" for t in p["tasks"]))

    def test_bounded_context_exact(self):
        p=self.ledger()["plan"]
        x=dr.context_slice(self.root,p,"S001:claim_logic")
        self.assertIn("2: This method",x["text"])
        self.assertEqual(x["end"],2)
        self.assertIn("evidence/prior.txt",x["sources"])

    def test_overbudget_fails(self):
        self.write("final/paper.tex","x"*400)
        p=self.ledger()["plan"]
        with self.assertRaisesRegex(ValueError,"budget exceeded"):
            dr.context_slice(self.root,p,"S001:claim_logic",max_chars=256)

    def test_valid_final(self):
        self.assertFalse(dr.validate(self.root,self.ledger(),final=True)["open_findings"])

    def test_stale_manuscript(self):
        a=self.ledger()
        self.write("final/paper.tex","Changed")
        with self.assertRaisesRegex(ValueError,"stale"):
            dr.validate(self.root,a)

    def test_stale_source(self):
        a=self.ledger()
        self.write("evidence/prior.txt","Changed")
        with self.assertRaisesRegex(ValueError,"stale"):
            dr.validate(self.root,a)

    def test_omitted_coverage(self):
        a=self.ledger()
        a["coverage"].pop()
        with self.assertRaisesRegex(ValueError,"coverage"):
            dr.validate(self.root,a,final=True)

    def test_duplicate_coverage(self):
        a=self.ledger()
        a["coverage"].append(a["coverage"][0])
        with self.assertRaisesRegex(ValueError,"duplicate"):
            dr.validate(self.root,a)

    def test_self_coverage(self):
        a=self.ledger()
        a["coverage"][0]["checked_by"]="Critic "
        with self.assertRaisesRegex(ValueError,"separate"):
            dr.validate(self.root,a)

    def test_meta_author(self):
        a=self.ledger()
        a["meta_reviewer"]="AUTHOR"
        with self.assertRaisesRegex(ValueError,"separate"):
            dr.validate(self.root,a)

    def test_score_cannot_override_p0(self):
        a=self.ledger()
        a["findings"]=[self.finding()]
        a["overall_score"]=100
        self.assertEqual(dr.validate(self.root,a)["open_severe"],["F1"])
        with self.assertRaisesRegex(ValueError,"draft only"):
            dr.validate(self.root,a,final=True)

    def test_self_verification(self):
        a=self.ledger()
        f=self.finding()
        f["verification"]["by"]="critic"
        a["findings"]=[f]
        with self.assertRaisesRegex(ValueError,"self"):
            dr.validate(self.root,a)

    def test_fabricated_anchor(self):
        a=self.ledger()
        f=self.finding()
        f["anchor"]["excerpt"]="Fabricated quote"
        a["findings"]=[f]
        with self.assertRaisesRegex(ValueError,"excerpt"):
            dr.validate(self.root,a)

    def test_unverified_dismissal(self):
        a=self.ledger()
        f=self.finding()
        f["status"]="dismissed"
        f["verification"]["verdict"]="refuted"
        a["findings"]=[f]
        with self.assertRaisesRegex(ValueError,"grounded"):
            dr.validate(self.root,a)

    def test_adjacent_resolutions_allowed(self):
        a=self.ledger()
        f=self.finding()
        f["status"]="resolved"
        f["verification"].update(verdict="refuted",manuscript_counterevidence=f["anchor"].copy())
        another=copy.deepcopy(f)
        another["id"]="F2"
        a["findings"]=[f,another]
        self.assertFalse(dr.validate(self.root,a,final=True)["open_severe"])

    def test_unavailable_search_no_pass(self):
        a=self.ledger()
        c=next(x for x in a["coverage"] if x["task"]=="ALL:novelty")
        c["search_log"]=[{"query":"fixture","cutoff":"2025-12-31","result":"empty"}]
        self.assertTrue(dr.validate(self.root,a)["limitations"])
        with self.assertRaisesRegex(ValueError,"draft only"):
            dr.validate(self.root,a,final=True)

    def test_supplied_only_search_no_pass(self):
        a=self.ledger()
        c=next(x for x in a["coverage"] if x["task"]=="ALL:baseline")
        c["scope"]="supplied_only"
        with self.assertRaisesRegex(ValueError,"restricted"):
            dr.validate(self.root,a,final=True)

    def test_wrong_source_search(self):
        a=self.ledger()
        c=next(x for x in a["coverage"] if x["task"]=="ALL:novelty")
        c["search_log"][0]["anchor"]["excerpt"]="Made up prior art."
        with self.assertRaisesRegex(ValueError,"excerpt"):
            dr.validate(self.root,a)

    def test_post_cutoff_source_rejected(self):
        a=self.ledger()
        c=next(x for x in a["coverage"] if x["task"]=="ALL:novelty")
        c["search_log"][0]["published"]="2026-01-01"
        with self.assertRaisesRegex(ValueError,"predate"):
            dr.validate(self.root,a)

    def test_inconsistent_cutoff_rejected(self):
        a=self.ledger()
        c=next(x for x in a["coverage"] if x["task"]=="ALL:novelty")
        c["search_log"][0]["cutoff"]="2026-01-01"
        with self.assertRaisesRegex(ValueError,"cutoff"):
            dr.validate(self.root,a)

    def test_fast_draft_only(self):
        with self.assertRaisesRegex(ValueError,"draft only"):
            dr.validate(self.root,self.ledger(mode="fast"),final=True)

    def test_include_blocks(self):
        self.write("final/paper.tex","\\section{I}\n\\input{hidden}\n")
        with self.assertRaisesRegex(ValueError,"draft only"):
            dr.validate(self.root,self.ledger(),final=True)

    def test_includegraphics_not_include(self):
        self.write("final/paper.tex","\\includegraphics{fig.pdf}\n")
        self.assertFalse(self.ledger()["plan"]["unresolved_includes"])

    def test_check_receipt_recomputed(self):
        a=self.ledger()
        f=self.finding()
        spec=json.loads((self.root/"evidence/check.json").read_text())
        result=rc.evaluate(spec)
        f["verification"]["checks"]=[{"path":"evidence/check.json","result":result}]
        a["findings"]=[f]
        dr.validate(self.root,a)
        result["actual"]="wrong"
        with self.assertRaisesRegex(ValueError,"reproducible"):
            dr.validate(self.root,a)

    def test_compare_dropped_or_downgraded_finding(self):
        a=self.ledger()
        a["findings"]=[self.finding()]
        b=copy.deepcopy(a)
        b["findings"]=[]
        with self.assertRaisesRegex(ValueError,"disappeared"):
            dr.compare(self.root,a,b)
        b=copy.deepcopy(a)
        b["findings"][0]["priority"]="P2"
        with self.assertRaisesRegex(ValueError,"downgraded"):
            dr.compare(self.root,a,b)

    def test_no_score_accept_and_verified_fix(self):
        a=self.ledger()
        a["findings"]=[self.finding()]
        b=copy.deepcopy(a)
        b["overall_score"]=100
        self.assertEqual(dr.compare(self.root,a,b)["decision"],"STOP_OR_REPAIR")
        f=b["findings"][0]
        f["status"]="resolved"
        f["verification"].update(verdict="refuted",manuscript_counterevidence=f["anchor"].copy())
        self.assertEqual(dr.compare(self.root,a,b)["decision"],"KEEP_REVIEWED_DRAFT")

    def test_checks_exact(self):
        self.assertEqual(rc.evaluate({"op":"relative_change","a":"0.84","b":"0.80","expected":"0.04"})["actual"],"1/20")
        self.assertTrue(rc.evaluate({"op":"paired_mean_difference","a":[3,5],"b":[2,4],"expected":1})["matches"])
        for spec in ({"op":"ratio","a":True,"b":1,"expected":1},{"op":"exec","a":1,"b":1,"expected":1}):
            with self.assertRaises(ValueError):
                rc.evaluate(spec)

    def test_specialist_optin_and_single_drawing(self):
        self.assertEqual(sr.route(self.root/"missing","ieee",False)["status"],"not_authorized")
        self.write("q1-paper-reviewer/SKILL.md","test")
        x=sr.route(self.root,"ieee",True)
        self.assertEqual(x["available"][0]["name"],"q1-paper-reviewer")
        self.assertIn("senior-ieee-reviewer",x["missing"])
        with self.assertRaises(ValueError):
            sr.route(self.root,"drawing",True)
        self.assertEqual(sr.route(self.root,"drawing",True,"drawio-skill")["missing"],["drawio-skill"])

    def test_specialist_symlink(self):
        self.write("real/SKILL.md","test")
        (self.root/"q1-paper-reviewer").symlink_to(self.root/"real")
        with self.assertRaisesRegex(ValueError,"symlink"):
            sr.route(self.root,"general",True)


if __name__=="__main__":
    unittest.main()
