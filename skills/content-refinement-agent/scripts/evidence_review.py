#!/usr/bin/env python3
"""V2.4 evidence-aware review: explicit attestations, local anchors, no automated truth claims."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import sys

import deep_review as dr
from integrity_io import digest, load_json, nonempty, scoped
from source_evidence_gate import occurrences, anchor as source_anchor

FACETS = {"support": {"yes","partial","no","contradicts","unknown"},
          "scope": {"matched","narrower","unknown"},
          "strength": {"matched","weaker","unknown"},
          "attribution": {"matched","mismatch","unknown"}}
VERDICTS = {"supported","weakly_supported","overstated","misrepresented","contradicted","unsupported","unverifiable"}
CUES = {"novelty": r"\b(?:first|novel|unprecedented|state[- ]of[- ]the[- ]art)\b",
        "causality": r"\b(?:causes?|proves?|guarantees?|always|never|all|eliminates?)\b",
        "comparison":r"\b(?:outperform\w*|superior|significant\w*|improv\w*|reduc\w*)\b",
        "math":r"\b(?:theorem|lemma|proof|bound|convergen\w*|optimal\w*)\b"}
ID = re.compile(r"[A-Za-z0-9_-]{1,80}\Z")

def key(value):
    if not isinstance(value,str) or not ID.fullmatch(value):
        raise ValueError("invalid record ID")
    return value

def indexed(rows, name, cap=5000):
    if not isinstance(rows,list) or len(rows)>cap:
        raise ValueError("invalid "+name)
    out={}
    for row in rows:
        i=key(row["id"])
        if i in out:raise ValueError("duplicate "+name+" ID")
        out[i]=row
    return out

def claim_verdict(facets):
    """Conservative classification of declared relation; no semantic inference."""
    if set(facets)!=set(FACETS) or any(facets[k] not in v for k,v in FACETS.items()):
        raise ValueError("incomplete/unknown evidence facets")
    s=facets["support"]
    if s=="contradicts":return "contradicted" if facets["scope"]=="matched" else "unverifiable"
    if facets["attribution"]=="mismatch":return "misrepresented"
    if s=="no":return "unsupported"
    if s=="unknown" or "unknown" in facets.values():return "unverifiable"
    if facets["strength"]=="weaker":return "overstated"
    if s=="partial" or facets["scope"]=="narrower":return "weakly_supported"
    return "supported"

def risk_index(root, paper):
    """Line locators only, never infer truth. Shared context remains exact and on demand."""
    f=scoped(root,paper);sha=digest(f);lines=f.read_text(encoding="utf-8").splitlines()
    risks=[]
    for n,line in enumerate(lines,1):
        tags=[k for k,p in CUES.items() if re.search(p,line,re.I)]
        if tags:risks.append({"line":n,"tags":tags})
    if digest(f)!=sha:raise ValueError("manuscript changed during index")
    return {"paper":paper,"sha256":sha,"line_count":len(lines),"risk_lines":risks,
            "scope":"heuristic retrieval cues only; inspect complete manuscript"}

def evidence_inventory(root, plan):
    p=plan; f=scoped(root,p["paper"])
    if digest(f)!=p["hashes"][p["paper"]]:raise ValueError("stale manuscript")
    cit=occurrences(f.read_text(encoding="utf-8")) if f.suffix.lower()==".tex" else []
    return {"paper_sha256":p["hashes"][p["paper"]],"segments":[s["id"] for s in p["segments"]],
            "citations":cit,"citation_parser":"latex occurrences" if f.suffix.lower()==".tex" else "none; explicit claims only"}

def quality_flags(record):
    if record["retraction"] not in ("retracted","not_reported","unknown") or record["kind"] not in ("article","preprint","other","unknown"):
        raise ValueError("invalid source quality state")
    flags=[]
    if record["retraction"]=="retracted":flags.append("retracted")
    if record["retraction"]=="unknown":flags.append("retraction_unverified")
    if record["kind"] in ("preprint","other","unknown"):flags.append(record["kind"])
    return flags

def duplicate_groups(rows):
    """Only exact semantic/anchor fingerprints; never merge disagreement or drop IDs."""
    groups={}
    for row in indexed(rows,"dedup",5000).values():
        # Explicitly require identical claim, verdict, source set and scope rather than fuzzy LLM dedup.
        sig=json.dumps({k:row[k] for k in ("claim_id","anchor","verdict","source_ids","scope")},sort_keys=True,ensure_ascii=False)
        groups.setdefault(sig,[]).append(key(row["id"]))
    return [v for v in groups.values() if len(v)>1]

def validate(root, deep_path, ledger, final=False):
    root=Path(root).resolve()
    path=scoped(root,deep_path)
    deep_sha=digest(path);deep=load_json(path);dr.validate(root,deep,final=final)
    p=deep["plan"]; inv=evidence_inventory(root,p)
    if ledger.get("schema")!=1 or ledger["deep_sha256"]!=deep_sha or ledger["paper_sha256"]!=inv["paper_sha256"]:
        raise ValueError("stale evidence review")
    author=p["author"];detector=dr.ident(ledger["detector"],"detector");verifier=dr.ident(ledger["verifier"],"verifier")
    if len({author,detector,verifier})!=3:raise ValueError("separate author, detector and verifier required")
    issues=[];warnings=[];all_source_paths=set(p["sources"])
    citations={x["id"]:x for x in inv["citations"]}
    sources=indexed(ledger["sources"],"source")
    identities={}; citation_identity={}
    for sid,s in sources.items():
        identity=nonempty(s["identity"],"source identity").strip()
        if identity in identities:raise ValueError("duplicate source identity")
        identities[identity]=sid
        keys=s.get("citation_keys",[])
        if not isinstance(keys,list) or len(set(keys))!=len(keys):raise ValueError("invalid source citation keys")
        for k in keys:
            nonempty(k,"citation key")
            if k in citation_identity:raise ValueError("citation key maps to multiple source identities")
            citation_identity[k]=sid
        if not isinstance(s["paths"],list) or not s["paths"] or len(set(s["paths"]))!=len(s["paths"]) or any(x not in all_source_paths or not x.startswith(("evidence/","inputs/")) for x in s["paths"]):
            raise ValueError("source paths must be in the approved plan")
        flags=quality_flags(s)
        if s["retraction"]!="unknown" or s["kind"]!="unknown":
            q=s.get("metadata")
            if not isinstance(q,dict) or q["path"] not in all_source_paths or not q["path"].startswith("evidence/"):raise ValueError("declared metadata state requires approved local metadata receipt")
            source_anchor(root,q)
            if identity.casefold() not in q["excerpt"].casefold():raise ValueError("metadata excerpt must contain source identity")
            if date.fromisoformat(s["checked_on"])>date.today():raise ValueError("future metadata date")
            nonempty(s["metadata_reason"],"metadata interpretation")
            if s.get("metadata_format")=="structured-v1":
                receipt=load_json(scoped(root,q["path"]))
                if any(receipt.get(k)!=s[k] for k in ("identity","retraction","kind","checked_on")):
                    raise ValueError("structured source metadata state disagrees with receipt")
                nonempty(receipt.get("provider"),"metadata provider")
            elif s.get("metadata_format") is not None:
                raise ValueError("unknown metadata format")
        if flags:warnings.append({"source":sid,"flags":flags})
    claims=indexed(ledger["claims"],"claim")
    seen_citations=set(); seen_spans=set()
    for cid,c in claims.items():
        lo,hi=dr.manuscript_anchor(root,p["paper"],c["anchor"])
        # Duplicate anchors with identical claim text cannot inflate coverage.
        signature=(lo,hi," ".join(c["anchor"]["excerpt"].split()))
        if signature in seen_spans:raise ValueError("duplicate claim anchor")
        seen_spans.add(signature)
        if type(c["material"]) is not bool:raise ValueError("explicit materiality required")
        nonempty(c["reason"],"claim rationale")
        if not isinstance(c["citation_ids"],list) or len(set(c["citation_ids"]))!=len(c["citation_ids"]):raise ValueError("invalid citation IDs")
        for x in c["citation_ids"]:
            if x not in citations or x in seen_citations or not lo<=citations[x]["line"]<=hi:
                raise ValueError("citation is missing, duplicated or outside claim anchor")
            if " ".join(citations[x]["command"].split()) not in " ".join(c["anchor"]["excerpt"].split()):
                raise ValueError("citation command absent from anchored claim excerpt")
            seen_citations.add(x)
        verdict=claim_verdict(c["facets"])
        if c["verdict"]!=verdict:raise ValueError("verdict does not follow declared facets")
        links=c["evidence"]
        if not isinstance(links,list) or len(links)>100:raise ValueError("invalid evidence links")
        cited_keys=set(); direct=0; contextual=0
        for link in links:
            s=sources[link["source_id"]]
            role=link["role"]
            if role not in ("direct","contrast","context"):raise ValueError("invalid source role")
            a=link["anchor"]
            if a["path"] not in s["paths"]:raise ValueError("source anchor not bound to source identity")
            source_anchor(root,a)
            if link.get("citation_id") is not None:
                x=link["citation_id"]
                if x not in c["citation_ids"] or x in cited_keys:raise ValueError("invalid/duplicate citation link")
                if not a["path"].startswith("evidence/"):raise ValueError("citation requires primary literature source")
                if link.get("citation_key")!=citations[x]["key"]:raise ValueError("citation key mismatch")
                if link.get("citation_key") not in s.get("citation_keys",[]):raise ValueError("citation source identity mapping missing")
                cited_keys.add(x)
            if role=="direct":
                direct+=1
                if s["retraction"]=="retracted":issues.append("retracted_direct:"+cid)
            else:contextual+=1
        if verdict in ("supported","weakly_supported","overstated","misrepresented","contradicted") and not direct:
            raise ValueError("declared evidence relation requires direct evidence")
        if set(c["citation_ids"])!=cited_keys and verdict!="unverifiable":
            raise ValueError("each citation occurrence needs anchored evidence or explicit unverifiable status")
        if c["material"] and verdict!="supported":
            issues.append("material_"+verdict+":"+cid)
    if seen_citations!=set(citations):raise ValueError("citation occurrence coverage incomplete")
    coverage=indexed(ledger["coverage"],"segment coverage")
    if set(coverage)!=set(inv["segments"]):raise ValueError("segment coverage incomplete")
    listed=set()
    for seg in p["segments"]:
        row=coverage[seg["id"]]
        if row["state"] not in ("checked","unavailable"):raise ValueError("invalid coverage state")
        nonempty(row["reason"],"coverage rationale")
        ids=row["claims"]
        if not isinstance(ids,list) or len(set(ids))!=len(ids):raise ValueError("invalid claim coverage")
        for cid in ids:
            c=claims[cid];lo,hi=dr.manuscript_anchor(root,p["paper"],c["anchor"])
            # Cross-segment claims are assigned by the first line.
            if cid in listed or not seg["start"]<=lo<=seg["end"]:raise ValueError("claim assigned to wrong segment")
            listed.add(cid)
        if row["state"]!="checked":issues.append("unavailable:"+seg["id"])
    if listed!=set(claims):raise ValueError("claim coverage incomplete")
    if final and issues:raise ValueError("draft only: "+", ".join(sorted(set(issues))))
    if digest(path)!=deep_sha or digest(scoped(root,p["paper"]))!=inv["paper_sha256"]:raise ValueError("inputs changed during review")
    return {"claims":len(claims),"citations":len(citations),"issues":sorted(set(issues)),"source_warnings":warnings,
            "scope":"Declared extraction and evidence relations, exact anchors; no proof of semantic completeness or source authenticity."}

def import_report(root,paper,report,normalized):
    """User-exported external review is inert data. No report parsing execution or automatic acceptance."""
    f=scoped(root,paper);r=scoped(root,report)
    if normalized["paper_sha256"]!=digest(f) or normalized["report_sha256"]!=digest(r):raise ValueError("stale external report")
    out=[]
    for item in indexed(normalized["comments"],"external comments",500).values():
        nonempty(item["comment"],"external comment")
        if item.get("anchor") is not None:dr.manuscript_anchor(root,paper,item["anchor"])
        out.append({"id":item["id"],"comment":item["comment"],"anchor":item.get("anchor"),"state":"unverified_external"})
    return {"provider":nonempty(normalized["provider"],"provider"),"comments":out,"report_sha256":normalized["report_sha256"]}

def advisory_findings(root,paper,rows,allowed_sources):
    """Style/gap feedback is advisory, independently grounded only when references exist."""
    result=[]
    for r in indexed(rows,"advisory",500).values():
        if r["kind"] not in ("style","gap"):raise ValueError("invalid advisory kind")
        dr.manuscript_anchor(root,paper,r["anchor"])
        nonempty(r["comment"],"advisory comment")
        ref=r.get("reference")
        if ref is not None:
            if ref["path"] not in allowed_sources:raise ValueError("advisory source not approved")
            source_anchor(root,ref)
        state="advisory_with_reference" if ref is not None else "unverified_advisory"
        result.append({"id":r["id"],"kind":r["kind"],"state":state})
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("index","verify"))
    p.add_argument("--workspace",type=Path,required=True);p.add_argument("--paper",default="final/paper.tex")
    p.add_argument("--deep-review",default="refinement/deep-review.json");p.add_argument("--evidence-review",default="refinement/evidence-review.json")
    p.add_argument("--final",action="store_true");a=p.parse_args()
    try:
        result=risk_index(a.workspace,a.paper) if a.action=="index" else validate(a.workspace,a.deep_review,load_json(scoped(a.workspace,a.evidence_review)),a.final)
        print(json.dumps(result,indent=2))
    except (ValueError,KeyError,TypeError,OSError,AttributeError) as e:
        print(f"BLOCK: {e}",file=sys.stderr);return 1
    return 0
if __name__=="__main__":sys.exit(main())
