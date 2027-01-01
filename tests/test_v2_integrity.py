"""Additional positive and negative regression tests for V2 contracts."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = {p.name:p for p in (ROOT/"skills").glob("*/scripts/*.py")}

def cli(script,*args):
    return subprocess.run([sys.executable,str(SCRIPTS[script]),*map(str,args)],cwd=ROOT,
                          capture_output=True,text=True)


class V2Regression(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.d = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def dump(self,name,obj):
        p=self.d/name;p.write_text(json.dumps(obj));return p

    def test_forged_evidence_ledger_blocked_then_valid_fixture(self):
        tex=self.d/"draft.tex";tex.write_text(r"Our accuracy is 87.4\%.")
        log=self.d/"log";log.write_text("Accuracy is 87.4%.")
        report=self.d/"report.json"
        args=["--paper",tex,"--log",log,"--out",report]
        self.assertEqual(cli("claim_evidence_gate.py",*args,"--strict").returncode,1)
        r=json.loads(report.read_text())
        self.assertEqual(r["summary"]["supported"],1)
        review=self.dump("review.json",{"paper_sha256":r["paper_sha256"],"log_sha256":r["log_sha256"],"reviewed_all_claims":True,"reviewer":"Synthetic test fixture",
            "claims":[{"id":r["supported"][0]["id"],"status":"verified","source":"fixture","locator":"line 1","metric":"accuracy","unit":"%","conditions":"synthetic case","evidence":"87.4%"}]})
        self.assertEqual(cli("claim_evidence_gate.py",*args,"--strict","--review",review).returncode,0)
        tex.write_text(r"Our accuracy is 99.9\%.")
        self.assertEqual(cli("claim_evidence_gate.py",*args,"--strict","--review",review).returncode,1)

    def test_checkpoint_detects_stale_inputs(self):
        for name in ("input","output"):(self.d/name).write_text(name)
        args=["--workspace",self.d,"--stage","outline"]
        self.assertEqual(cli("checkpoint.py","record",*args,"--inputs","input","--outputs","output").returncode,0)
        self.assertEqual(cli("checkpoint.py","verify",*args).returncode,0)
        (self.d/"input").write_text("changed")
        self.assertEqual(cli("checkpoint.py","verify",*args).returncode,1)

    def test_checkpoint_rejects_traversal(self):
        (self.d/"output").write_text("x")
        self.assertEqual(cli("checkpoint.py","record","--workspace",self.d,"--stage","outline","--inputs","../outside","--outputs","output").returncode,1)

    def test_prepare_batches_scope_and_redacts(self):
        src=self.d/"results.json";src.write_text('{"api_key":"fake-test-secret-123","email":"test@example.com","accuracy":84}')
        manifest=self.dump("manifest.json",{"selected_project":str(self.d),"search_roots":[str(self.d)],"files":[{"path":str(src),"size_bytes":src.stat().st_size,"mtime_ns":src.stat().st_mtime_ns}]})
        approval=self.dump("approval.json",{"manifest_sha256":hashlib.sha256(manifest.read_bytes()).hexdigest(),"approved_paths":[str(src)]})
        out=self.d/"sanitized"
        r=cli("prepare_batches.py","--manifest",manifest,"--approval",approval,"--out",out)
        self.assertEqual(r.returncode,0,r.stderr)
        data=next(out.glob("*.json")).read_text()
        self.assertNotIn("fake-test-secret-123",data);self.assertNotIn("test@example.com",data);self.assertIn("84",data)
        approval.write_text("{}")
        self.assertEqual(cli("prepare_batches.py","--manifest",manifest,"--approval",approval,"--out",self.d/"bad").returncode,1)

    def test_dedupe_min_ceiling(self):
        raw=self.dump("raw.json",{"papers":[{"title":"Test","paperId":"test"}]})
        out=self.d/"out.json"
        self.assertEqual(cli("dedupe_by_id.py","--in",raw,"--out",out).returncode,0)
        self.assertEqual(json.loads(out.read_text())["min_cite_paper_count"],1)

    def test_final_citation_requires_verification(self):
        data={"papers":[{"title":"Fixture","year":2024,"authors":[{"name":"Author"}],"abstract":"test","paperId":"test"}],"min_cite_paper_count":1}
        pool=self.dump("pool.json",data)
        self.assertEqual(cli("validate_pool.py","--pool",pool,"--final").returncode,1)
        data["papers"][0]["primary_source_review"]={"verified":True,"source":"fixture","locator":"page 1","reviewer":"Synthetic fixture"}
        pool.write_text(json.dumps(data))
        self.assertEqual(cli("validate_pool.py","--pool",pool,"--final").returncode,0)

    def test_weighted_review_rejects_unearned_overall(self):
        names=["scientific_depth","technical_execution","logical_flow","writing_clarity","evidence_presentation","academic_style"]
        def score(v,o):return {"axis_scores":{k:{"score":v} for k in names},"overall_score":o}
        prev=self.dump("prev",score(60,60));curr=self.dump("curr",score(81,99))
        self.assertEqual(cli("score_delta.py","--prev",prev,"--curr",curr).returncode,3)
        curr.write_text(json.dumps(score(81,81)))
        self.assertEqual(cli("score_delta.py","--prev",prev,"--curr",curr).returncode,5)

    def test_da_tracks_unresolved_ids(self):
        findings=[{"round":1,"findings":[{"id":"x","severity":"critical","resolved":False,"conceded":False}]},
                  {"round":2,"findings":[{"id":"y","severity":"minor","resolved":True,"conceded":False}]}]
        log=self.dump("da",{"rounds":findings})
        self.assertEqual(cli("concession_guard.py","--log",log).returncode,1)
        findings[1]["findings"].append({"id":"x","severity":"critical","resolved":True,"conceded":False})
        log.write_text(json.dumps({"rounds":findings}))
        self.assertEqual(cli("concession_guard.py","--log",log).returncode,0)

    def test_eda_scientific_units_and_tsv(self):
        log=self.d/"eda";log.write_text("Clock period: 1200 ps\nslack (VIOLATED) -50 ps\nTotal Dynamic Power: 2e-6 W\n")
        r=cli("extract_eda_wireless_logs.py","--in",log,"--type","eda")
        self.assertIn("1.200",r.stdout);self.assertIn("-0.050",r.stdout);self.assertIn("0.002 | mW",r.stdout);self.assertNotIn("Max Clock Frequency",r.stdout)
        log.write_text("SNR\tBER\n0\t0.1\n1\t0.01")
        r=cli("extract_eda_wireless_logs.py","--in",log,"--type","wireless")
        self.assertIn("| SNR | BER |",r.stdout)

    def test_pareto_and_ecdf_pairing(self):
        sys.path.insert(0,str(SCRIPTS["render_matplotlib.py"].parent))
        from render_matplotlib import pareto_mask,make_axes,render_cdf
        self.assertEqual(pareto_mask([1,2,3],[1,2,1],"max","max").tolist(),[False,True,True])
        spec={"type":"cdf","series":[{"x":[3,1,2],"y":[1,.2,.6]}]}
        fig,ax=make_axes(spec);render_cdf(ax,spec)
        self.assertEqual(list(ax.lines[0].get_ydata()),[.2,.6,1])
        import matplotlib.pyplot as plt
        plt.close(fig)

    def test_setup_noninteractive_opt_in(self):
        target=self.d/"skills"
        r=subprocess.run(["bash",str(ROOT/"setup.sh"),"--target",str(target)],capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(len(list(target.iterdir())),9)
        self.assertTrue((target/"paper-orchestra").is_symlink())

if __name__=="__main__":unittest.main()
