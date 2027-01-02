#!/usr/bin/env python3
"""Prepare an authorized local SPOT export; never fetch, publish, or mix gold with reviewer input."""
import argparse
import hashlib
import json
from pathlib import Path

def fingerprint(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False,allow_nan=False).encode()).hexdigest()


def load(path):
    if path.suffix == ".parquet":
        import pyarrow.parquet as pq  # optional dataset-only dependency
        return pq.read_table(path).to_pylist()
    if path.suffix == ".jsonl":
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return json.loads(path.read_text(encoding="utf-8"))


def split(rows):
    papers, gold, sources = {}, {}, {}
    for row in rows:
        source=row["doi/arxiv_id"]
        content=row["paper_content"]
        if not isinstance(source,str) or not source.strip() or not isinstance(content,list) or not content:
            raise ValueError("missing source ID or multimodal paper content")
        images=0
        for block in content:
            if block["type"]=="image_url":
                if not isinstance(block["image_url"],dict) or not isinstance(block["image_url"].get("url"),str):
                    raise ValueError("missing image representation")
                images+=1
            elif block["type"]=="text":
                if not isinstance(block["text"],str):
                    raise ValueError("missing text segment")
            else:
                raise ValueError("unknown content modality; do not silently drop")
        pid="P-"+hashlib.sha256(source.encode()).hexdigest()[:24]
        paper={"paper_id":pid,"content":content,"image_blocks":images}
        if pid in papers and (sources[pid]!=source or papers[pid]!=paper):
            raise ValueError("conflicting paper content, or hashed ID collision")
        papers[pid]=paper
        sources[pid]=source
        label={k:row[k] for k in ("error_location","error_annotation","error_category","error_severity")}
        if not isinstance(label["error_annotation"],str) or not label["error_annotation"].strip():
            raise ValueError("missing adjudicated annotation")
        gid="G-"+fingerprint([pid,label])[:24]
        if gid in gold:
            raise ValueError("duplicate gold annotation")
        gold[gid]={"gold_id":gid,"paper_id":pid,**label}
    if not papers:
        raise ValueError("empty dataset")
    return list(papers.values()),list(gold.values())


def write_split(rows, reviewer_dir, gold_dir, source_sha, revision):
    reviewer_dir,gold_dir=Path(reviewer_dir).resolve(),Path(gold_dir).resolve()
    if reviewer_dir==gold_dir or reviewer_dir.is_relative_to(gold_dir) or gold_dir.is_relative_to(reviewer_dir):
        raise ValueError("use disjoint reviewer and adjudicator directories")
    if reviewer_dir.exists() or gold_dir.exists():
        raise ValueError("output directories must be new")
    papers,gold=split(rows)
    reviewer_dir.mkdir(parents=True)
    gold_dir.mkdir(parents=True)
    for p in papers:
        (reviewer_dir/(p["paper_id"]+".json")).write_text(json.dumps(p,ensure_ascii=False),encoding="utf-8")
    (gold_dir/"gold.json").write_text(json.dumps(gold,ensure_ascii=False,indent=2),encoding="utf-8")
    manifest={"revision":revision,"source_sha256":source_sha,"papers":len(papers),"annotations":len(gold),
              "image_blocks":sum(p["image_blocks"] for p in papers),
              "paper_hashes":{p["paper_id"]:fingerprint(p) for p in papers},
              "gold_sha256":fingerprint(gold),"scope":"prepared only; no review predictions or quality scores"}
    (gold_dir/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    return manifest


def score(papers, gold, predictions, matches):
    """Strict one-to-one, same-paper matching adjudicated outside the reviewer.
    Unmatched predictions are benchmark-nonmatches, not necessarily scientific false positives.
    """
    pids=set(papers)
    if len(pids)!=len(papers):
        raise ValueError("duplicate paper IDs")
    def index(entries,key):
        result={}
        for row in entries:
            i=row[key]
            if i in result or row["paper_id"] not in pids:
                raise ValueError("duplicate or unknown paper/entry ID")
            result[i]=row
        return result
    g=index(gold,"gold_id"); p=index(predictions,"prediction_id")
    used_g,used_p=set(),set()
    for match in matches:
        gi,pi=match["gold_id"],match["prediction_id"]
        if gi in used_g or pi in used_p or g[gi]["paper_id"]!=p[pi]["paper_id"]:
            raise ValueError("duplicate or cross-paper match")
        if not isinstance(match["adjudicator"],str) or not match["adjudicator"].strip() or not isinstance(match["reason"],str) or not match["reason"].strip():
            raise ValueError("independent match rationale required")
        used_g.add(gi);used_p.add(pi)
    tp=len(used_g); predicted=len(p); expected=len(g)
    return {"matches":tp,"predictions":predicted,"gold":expected,
            "precision":tp/predicted if predicted else None,"recall":tp/expected if expected else None,
            "f1":2*tp/(predicted+expected) if predicted+expected else None,
            "unmatched_predictions":predicted-tp,"missed_annotations":expected-tp,
            "negative_papers_with_predictions":len({v["paper_id"] for v in p.values()}-{v["paper_id"] for v in g.values()}),
            "scope":"Gold is not exhaustive; unmatched predictions require additional validity adjudication."}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,required=True)
    p.add_argument("--revision",required=True)
    p.add_argument("--reviewer-dir",type=Path,required=True)
    p.add_argument("--gold-dir",type=Path,required=True)
    a=p.parse_args()
    with a.input.open("rb") as f: sha=hashlib.file_digest(f,"sha256").hexdigest()
    data=load(a.input)
    with a.input.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=sha:
            raise ValueError("input changed during import")
    manifest=write_split(data,a.reviewer_dir,a.gold_dir,sha,a.revision)
    print(json.dumps({k:v for k,v in manifest.items() if k!="paper_hashes"},indent=2))

if __name__=="__main__":
    main()
