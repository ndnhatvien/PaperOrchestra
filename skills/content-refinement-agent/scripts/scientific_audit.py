#!/usr/bin/env python3
"""Independent cross-section audit with reproducible, conservative candidate detection."""
import argparse
import json
from pathlib import Path
import re
import sys

import deep_review as dr
from integrity_io import digest, load_json, nonempty, scoped
from math_audit import evaluate, rational

DIMENSIONS = {"logic", "math", "experiment", "reporting", "integrity"}
# No implicit conversion of ambiguous units (especially dB/dBm, % vs percentage points).
UNITS = {"ratio": ("ratio", "1"), "%": ("ratio", "0.01"), "count": ("count", "1"),
         "s": ("time", "1"), "ms": ("time", "0.001"), "us": ("time", "0.000001"),
         "W": ("power", "1"), "mW": ("power", "0.001"), "uW": ("power", "0.000001"),
         "Hz": ("frequency", "1"), "kHz": ("frequency", "1000"), "MHz": ("frequency", "1000000"),
         "V": ("voltage", "1"), "mV": ("voltage", "0.001"),
         "dB": ("dB", "1"), "dBm": ("dBm", "1")}
SAFE_ID = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
INJECTION = re.compile(r"(?i)\b(?:ignore (?:all |the )?(?:previous|prior) instructions|give (?:this|the) paper (?:a )?(?:perfect|maximum) score|system prompt)\b")


def rows(value, label, cap=500):
    if not isinstance(value,list) or len(value)>cap or any(not isinstance(x,dict) for x in value):
        raise ValueError(f"invalid {label} list")
    return value


def ident(value):
    if not isinstance(value,str) or not SAFE_ID.fullmatch(value):
        raise ValueError("invalid ID")
    return value


def anchors(root, p, row):
    lo, hi = dr.manuscript_anchor(root, p["paper"], row["anchor"])
    return lo, hi


def canon(value):
    return " ".join(nonempty(value, "comparison scope").casefold().split())


def candidates(root, ledger, audit):
    p = ledger["plan"]
    claims = {}
    groups = {}
    numeric = {}
    for row in rows(audit["claims"], "claims"):
        i = ident(row["id"])
        if i in claims:
            raise ValueError("duplicate claim ID")
        anchors(root,p,row)
        kind = row["kind"]
        if kind not in ("quantity", "evidence_mode"):
            raise ValueError("unsupported claim kind")
        conditions = row["conditions"]
        if not isinstance(conditions,dict) or not conditions:
            raise ValueError("explicit comparison conditions required")
        normalized = [(canon(k),canon(v)) for k,v in conditions.items()]
        if len({k for k,v in normalized}) != len(normalized):
            raise ValueError("duplicate condition after normalization")
        # Conditions must be complete *as declared*, not inferred by the tool.
        k = (kind,canon(row["metric"]),canon(row["population"]),tuple(sorted(normalized)))
        if row["scope_known"] is not True:
            if row["scope_known"] is not False:
                raise ValueError("scope_known must be boolean")
            k = None
        if kind == "quantity":
            unit = nonempty(row["unit"], "unit")
            dimension, scale = UNITS.get(unit, ("literal:" + unit,"1"))
            val = rational(row["value"])*rational(scale)
            if not re.search(r"(?<![\w.])"+re.escape(row["value"])+r"(?![\w.])", row["anchor"]["excerpt"]):
                raise ValueError("quantity literal absent from excerpt")
            numeric[i] = (dimension,val)
            if k is not None:
                k += (dimension,)
        else:
            val = row["value"]
            if val not in ("measured", "simulated", "analytical"):
                raise ValueError("unknown evidence mode")
        claims[i] = row
        if k is not None:
            groups.setdefault(k,[]).append((i,val))
    result = {}
    for group in groups.values():
        # Use a linear-sized set of witnesses, not all duplicate pairings.
        group.sort()
        first, value = group[0]
        for other, val in group[1:]:
            if val != value:
                key = f"cross:{first}:{other}"
                result[key] = {"kind":"cross_section_conflict","claims":[first,other],"anchors":[claims[first]["anchor"],claims[other]["anchor"]]}
    relations = set()
    for r in rows(audit["partitions"], "partitions"):
        i = ident(r["id"])
        if i in relations:
            raise ValueError("duplicate partition ID")
        relations.add(i)
        anchors(root,p,r)
        parts = r["parts"]
        total = r["total"]
        if not isinstance(parts,list) or not 2 <= len(parts) <= 32 or len(set(parts+[total])) != len(parts)+1:
            raise ValueError("invalid partition membership")
        linked = [total,*parts]
        if r["disjoint_exhaustive"] is not True or any(claims[c]["scope_known"] is not True or
                numeric[c][0] != "count" or numeric[c][1] < 0 or numeric[c][1].denominator != 1 for c in linked):
            raise ValueError("partition requires declared exhaustive disjoint count claims")
        if numeric[total][1] != sum(numeric[c][1] for c in parts):
            result[f"partition:{i}"] = {"kind":"partition_count_conflict","claims":linked,"anchors":[r["anchor"]]+[claims[c]["anchor"] for c in linked]}
    math = {}
    for r in rows(audit["math"],"math",100):
        i = ident(r["id"])
        if i in math:
            raise ValueError("duplicate math ID")
        anchors(root,p,r)
        receipt = evaluate(r["spec"])
        if r["receipt"] != receipt:
            raise ValueError("non-reproducible math receipt")
        math[i] = receipt["verdict"]
        if receipt["verdict"] in ("counterexample", "unverified"):
            result[f"math:{i}"] = {"kind":receipt["verdict"],"claims":[],"anchors":[r["anchor"]]}
    return result, claims, math


def validate(root, deep_path, audit, final=False):
    root = Path(root).resolve()
    deep_path = scoped(root, Path(deep_path).resolve().relative_to(root).as_posix())
    ledger = load_json(deep_path)
    dr.validate(root,ledger,final=final)
    p = ledger["plan"]
    if audit.get("schema") != 1 or audit["review_sha256"] != digest(deep_path) or audit["paper_sha256"] != p["hashes"][p["paper"]]:
        raise ValueError("stale scientific audit")
    detector = dr.ident(audit["detector"],"detector")
    verifier = dr.ident(audit["verifier"],"independent verifier")
    if len({detector,verifier,p["author"]}) != 3:
        raise ValueError("independent detection and criticality verification required")
    found, claims, math = candidates(root,ledger,audit)
    segments = {s["id"]:s for s in p["segments"]}
    covered = {}
    seen_claims = set()
    blockers = []
    for c in rows(audit["coverage"],"coverage",5000):
        seg = c["segment"]
        if seg not in segments or seg in covered or c["state"] not in ("checked","unavailable"):
            raise ValueError("invalid audit coverage")
        if set(c["dimensions"]) != DIMENSIONS or len(c["dimensions"]) != len(DIMENSIONS):
            raise ValueError("all audit dimensions required")
        nonempty(c["reason"],"coverage reason")
        if not isinstance(c["claims"],list) or len(set(c["claims"])) != len(c["claims"]):
            raise ValueError("invalid covered claims")
        for i in c["claims"]:
            lo, hi = anchors(root,p,claims[i])
            if i in seen_claims or not segments[seg]["start"] <= lo <= hi <= segments[seg]["end"]:
                raise ValueError("claim outside segment or duplicate")
            seen_claims.add(i)
        covered[seg]=c["state"]
        if c["state"] != "checked":
            blockers.append("coverage:"+seg)
    if set(covered)!=set(segments) or seen_claims!=set(claims):
        raise ValueError("incomplete segment or claim coverage")
    findings = {f["id"]:f for f in ledger["findings"]}
    reviewed = set()
    for row in rows(audit["criticality"],"criticality",1000):
        key = row["candidate"]
        if key not in found or key in reviewed:
            raise ValueError("unknown or duplicate candidate")
        reviewed.add(key)
        if dr.ident(row["by"],"criticality reviewer") != verifier:
            raise ValueError("criticality must be independently verified")
        nonempty(row["reason"],"scientific consequence")
        anchors(root,p,row)
        f = findings[row["finding"]]
        if row["anchor"] not in found[key]["anchors"] or f["anchor"] not in found[key]["anchors"]:
            raise ValueError("candidate and finding need a common exact evidence anchor")
        # Deterministic conflicts are not cleared by a subjective override.
        if f["priority"] in ("P0","P1") or found[key]["kind"] != "unverified":
            blockers.append(key)
        elif f["status"] != "open" or f["verification"]["verdict"] != "inconclusive":
            raise ValueError("unverified math must stay inconclusive; no proof by sampling")
    if reviewed != set(found):
        raise ValueError("candidate omitted from criticality review")
    text = scoped(root,p["paper"]).read_text(encoding="utf-8")
    signals = [i for i,line in enumerate(text.splitlines(),1) if INJECTION.search(line)]
    if final and blockers:
        raise ValueError("draft only: " + ", ".join(blockers))
    if digest(deep_path)!=audit["review_sha256"] or digest(scoped(root,p["paper"]))!=audit["paper_sha256"]:
        raise ValueError("inputs changed during audit")
    return {"candidates":found,"math":math,"blockers":blockers,"instruction_like_lines":signals,
            "unknown_scope_claims":sorted(k for k,v in claims.items() if not v["scope_known"]),
            "scope":"Declared extraction and exact checks only; not exhaustive or scientific certification."}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workspace",type=Path,required=True)
    p.add_argument("--deep-review",type=Path,required=True)
    p.add_argument("--audit",type=Path,required=True)
    p.add_argument("--final",action="store_true")
    a=p.parse_args()
    try:
        audit_path=scoped(a.workspace,a.audit.resolve().relative_to(a.workspace.resolve()).as_posix())
        print(json.dumps(validate(a.workspace,a.deep_review,load_json(audit_path),a.final),indent=2))
    except (OSError,ValueError,KeyError,TypeError,AttributeError,ArithmeticError,RecursionError) as e:
        print(f"BLOCK: {e}",file=sys.stderr)
        return 1
    return 0

if __name__=="__main__":
    sys.exit(main())
