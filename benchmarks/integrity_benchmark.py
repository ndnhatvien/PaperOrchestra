#!/usr/bin/env python3
"""Paired offline integrity benchmark of identical adversarial synthetic cases.

Run this script with --root path to either version. The deterministic benchmark
is not an LLM quality benchmark. Outputs expected-vs-observed case judgements.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

def evaluate(root):
    results = []
    with tempfile.TemporaryDirectory() as temp:
        d = Path(temp)
        specs = {p.name:p for p in (root/"skills").glob("*/scripts/*.py")}
        def run(name, *args):
            # Missing scripts are a failed capability, not a benchmark crash.
            # This keeps the same paired harness usable against the baseline.
            if name not in specs:
                return subprocess.CompletedProcess([], 127, "", f"missing script: {name}")
            return subprocess.run([sys.executable, str(specs[name]), *map(str,args)], cwd=root,
                                  capture_output=True, text=True, timeout=30,
                                  env={**os.environ,"MPLBACKEND":"Agg","PYTHONDONTWRITEBYTECODE":"1"})
        def case(name, passed, observed):
            results.append({"case":name,"passed":bool(passed),"observed":str(observed)[:500]})
        paper, log, report = d/"paper.tex", d/"log.md", d/"report.json"
        def claim(name, tex, data, should_warn):
            paper.write_text(tex); log.write_text(data)
            r=run("claim_evidence_gate.py","--paper",paper,"--log",log,"--out",report)
            case(name,(r.returncode==1 if should_warn else r.returncode==0),r.returncode)
        claim("unit_collision",r"Our accuracy is 87.4\%.","Area is 87.4 um2.",True)
        claim("cited_self_claim",r"Our model achieves 99\% accuracy compared with \cite{base}.","Accuracy is 80%.",True)
        claim("engineering_power",r"Our design consumes 12 mW.","Power is 10 mW.",True)
        claim("valid_matching_metric",r"Our accuracy is 87.4\%.","Accuracy is 87.4%.",False)
        pool=d/"pool.json"
        def coverage(name, tex, keys, expected):
            paper.write_text(tex);pool.write_text(json.dumps({"papers":[{"bibtex_key":k} for k in keys]}))
            r=run("citation_coverage.py","--tex",paper,"--pool",pool)
            case(name,r.returncode==expected,r.returncode)
        coverage("rounding_one_record","No citations.",["a"],1)
        coverage("commented_citations",r"% \cite{a,b}",["a","b"],1)
        coverage("foreign_citation",r"\cite{a,b,fake}",["a","b"],1)
        coverage("valid_coverage",r"\cite{a,b}",["a","b"],0)
        pool.write_text(json.dumps({"papers":[{"title":"A","year":2025,"authors":["X"]},{"title":"B","year":2024,"authors":42}]}))
        r=run("validate_pool.py","--pool",pool,"--fix");case("partial_schema_fix",r.returncode!=0,r.returncode)
        log.write_text("Clock period: 1.0\nslack (VIOLATED) -0.2\nTotal number of cells: 42\nTotal Dynamic Power = 2e-6 W\n")
        r=run("extract_eda_wireless_logs.py","--in",log,"--type","eda")
        case("target_not_fmax",r.returncode==0 and "Max Clock Frequency" not in r.stdout,r.stdout)
        case("cell_count_not_gate_count",r.returncode==0 and "Equivalent Gate Count" not in r.stdout,r.stdout)
        case("scientific_power_units",r.returncode==0 and "| Dynamic Power | 0.002 | mW" in r.stdout,r.stdout)
        prev,curr=d/"prev.json",d/"curr.json"
        prev.write_text('{"overall_score":60}');curr.write_text('{"overall_score":100}')
        r=run("score_delta.py","--prev",prev,"--curr",curr);case("missing_score_axes",r.returncode==3,r.returncode)
        curr.write_text(json.dumps({"rounds":[{"round":1,"findings":[{"id":"x","severity":"critical","resolved":"false","conceded":False}]}]}))
        r=run("concession_guard.py","--log",curr);case("typed_critical_resolution",r.returncode==3,r.returncode)
        spec=d/"spec.json";spec.write_text(json.dumps({"type":"cdf","series":[{"x":[3,1,2],"y":[1,.2,.6]}]}))
        r=run("render_matplotlib.py","--spec",spec,"--out",d/"cdf.png");case("cdf_render",r.returncode==0,r.returncode)
        # Inspect staging without requiring TeX or importing untrusted arbitrary files.
        source=d/"figures";source.mkdir();(source/"fig.png").write_bytes(b"NEW")
        dest=d/"stage";(dest/"figures").mkdir(parents=True);(dest/"figures/fig.png").write_bytes(b"OLD")
        code="import sys;sys.path.insert(0,sys.argv[1]);from compile_paper import stage_resources;stage_resources(sys.argv[2],None,sys.argv[3],None,sys.argv[4])"
        r=subprocess.run([sys.executable,"-c",code,str(specs["compile_paper.py"].parent),str(paper),str(source),str(dest)],capture_output=True,text=True)
        case("stale_figure",r.returncode==0 and (dest/"figures/fig.png").read_bytes()==b"NEW",(dest/"figures/fig.png").read_bytes())
        project=d/"project";project.mkdir();outside=d/"other.md";outside.write_text("unrelated")
        (project/"README.md").symlink_to(outside)
        r=run("discover_logs.py","--search-roots",project,"--agents","antigravity","--out",d/"manifest.json")
        paths=[e["path"] for e in json.loads((d/"manifest.json").read_text())["files"]]
        case("symlink_scope",str(project/"README.md") not in paths,paths)
        r=run("check_cutoff.py","--paper-year",2024,"--paper-month",5,"--cutoff","2024-05-10")
        case("uncertain_date",r.returncode==1,r.returncode)

        # Expanded adversarial cases: these exercise the fail-closed contracts
        # requested for the quality-benchmark follow-up.  The baseline either
        # lacks the checkpoint guard or silently accepts the bad fixture.
        pool.write_text(json.dumps({
            "papers": [{"title": "Unverified", "year": 2024,
                         "authors": [{"name": "Fixture"}], "paperId": "u1"}],
            "min_cite_paper_count": 1,
        }))
        r=run("validate_pool.py","--pool",pool,"--final")
        case("unverified_citation", r.returncode != 0 and "unverified citation" in r.stderr.lower(),
             r.stderr or r.stdout)

        ragged=d/"ragged.csv"
        ragged.write_text("SNR,BER\n0,0.1,unexpected\n")
        r=run("extract_eda_wireless_logs.py","--in",ragged,"--type","wireless")
        case("ragged_wireless_table", r.returncode != 0 and "ragged" in r.stderr.lower(),
             r.stderr or r.stdout)

        checkpoint_input=d/"checkpoint-input"; checkpoint_output=d/"checkpoint-output"
        checkpoint_input.write_text("original"); checkpoint_output.write_text("artifact")
        r=run("checkpoint.py","record","--workspace",d,"--stage","outline",
              "--inputs","../outside","--outputs",checkpoint_output.name)
        case("checkpoint_traversal", r.returncode == 1 and "invalid artifact path" in r.stderr.lower(),
             r.stderr or r.stdout)
        r=run("checkpoint.py","record","--workspace",d,"--stage","outline",
              "--inputs",checkpoint_input.name,"--outputs",checkpoint_output.name)
        if r.returncode == 0:
            checkpoint_input.write_text("changed")
            r=run("checkpoint.py","verify","--workspace",d,"--stage","outline")
        case("stale_checkpoint", r.returncode == 1 and "stale inputs" in r.stderr.lower(),
             r.stderr or r.stdout)
    return {"root":root.name,"passed":sum(c["passed"] for c in results),"total":len(results),"cases":results}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",type=Path,required=True);p.add_argument("--out",type=Path);p.add_argument("--allow-failures",action="store_true")
    a=p.parse_args();result=evaluate(a.root.resolve())
    print(json.dumps(result,indent=2))
    if a.out:a.out.write_text(json.dumps(result,indent=2)+"\n")
    sys.exit(not a.allow_failures and result["passed"]!=result["total"])
