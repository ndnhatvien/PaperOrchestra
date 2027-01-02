#!/usr/bin/env python3
"""Plan and validate evidence-linked manuscript review; never execute a model or certify science."""
import argparse
from datetime import date
import json
from pathlib import Path
import re
import sys
import subprocess

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "paper-orchestra/scripts"))
from integrity_io import atomic_json, digest, load_json, nonempty, scoped
from source_evidence_gate import anchor as source_anchor
from review_checks import evaluate

MODES = ("fast", "standard", "expert")
DOMAINS = ("general", "ieee", "ic", "wireless")
PRIORITY = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
SECTION = re.compile(r"^\s*(?:\\(?:sub)*section\*?\{[^}]+\}|#{1,4}\s+.+)")
DENSE = re.compile(r"\\(?:begin\{(?:equation|align|gather|table|algorithm)|frac|sum|forall)|\b(?:theorem|lemma|proof|variance|ablation|baseline|PVT|SINR)\b", re.I)
MAX_LINES = 60
FINAL_SOURCES = {"inputs/experimental_log.md", "inputs/conference_guidelines.md", "final/refs.bib", "citation_pool.json"}


def ident(value, label):
    result = nonempty(value, label).strip().casefold()
    return result


def plan(root, paper, sources, mode, domain, author):
    root = Path(root).resolve()
    if mode not in MODES or domain not in DOMAINS:
        raise ValueError("invalid mode/domain")
    author = ident(author, "author identity")
    if not isinstance(sources, list) or len(set(sources)) != len(sources) or paper in sources:
        raise ValueError("sources must be unique, explicit and separate from paper")
    paths = [paper, *sorted(sources)]
    files = {p: digest(scoped(root, p)) for p in paths}
    lines = scoped(root, paper).read_text(encoding="utf-8").splitlines()
    if not lines or not any(s.strip() for s in lines):
        raise ValueError("empty manuscript")
    starts = [0]
    for i, line in enumerate(lines[1:], 1):
        if i - starts[-1] >= MAX_LINES or SECTION.match(line):
            starts.append(i)
    segments, tasks = [], []
    for i, (lo, hi) in enumerate(zip(starts, starts[1:] + [len(lines)]), 1):
        sid = f"S{i:03}"
        text = "\n".join(lines[lo:hi])
        dense = bool(DENSE.search(text))
        segments.append({"id": sid, "start": lo+1, "end": hi, "dense": dense})
        roles = ["claim_logic"] if mode == "fast" else ["claim_logic", "evidence"]
        if mode != "fast" and (dense or mode == "expert"):
            roles.extend(["math", "experiment"])
        if mode == "expert" and domain != "general":
            roles.append("domain")
        for role in roles:
            tasks.append({"id": f"{sid}:{role}", "segment": sid, "role": role,
                          "budget": "high" if dense and role in ("math", "experiment") else "bounded"})
    if mode != "fast":
        # Whole-paper tasks catch dependencies and technical material the simple
        # section heuristic cannot recognize.
        roles = ["novelty", "baseline", "citation", "cross_section", "math", "experiment", "visual"]
        if domain != "general":
            roles.append("domain")
        for role in roles:
            tasks.append({"id": f"ALL:{role}", "segment": "ALL", "role": role, "budget": "bounded"})
    if any(digest(scoped(root, p)) != h for p, h in files.items()):
        raise ValueError("inputs changed while planning")
    includes = bool(re.search(r"\\(?:input|include|subfile|import|subimport)(?![A-Za-z@])\s*(?:\{|\[|[^\s%])", "\n".join(lines)))
    return {"schema": 1, "paper": paper, "sources": sorted(sources), "hashes": files,
            "mode": mode, "domain": domain, "author": author, "segments": segments,
            "tasks": tasks, "unresolved_includes": includes}



def context_slice(root, p, task_id, start=None, end=None, max_chars=12000):
    """Bounded exact manuscript text for a task; source IDs remain accessible."""
    if plan(root, p["paper"], p["sources"], p["mode"], p["domain"], p["author"]) != p:
        raise ValueError("stale plan")
    task = next((x for x in p["tasks"] if x["id"] == task_id), None)
    if task is None or type(max_chars) is not int or not 256 <= max_chars <= 64000:
        raise ValueError("unknown task or invalid context budget")
    lines = scoped(root, p["paper"]).read_text(encoding="utf-8").splitlines()
    seg = next((x for x in p["segments"] if x["id"] == task["segment"]), None)
    lo, hi = (seg["start"], seg["end"]) if seg else (1, len(lines))
    start, end = lo if start is None else start, hi if end is None else end
    if type(start) is not int or type(end) is not int or not 1 <= start <= end <= len(lines):
        raise ValueError("invalid context bounds")
    text = "\n".join(f"{n}: {lines[n-1]}" for n in range(start, end+1))
    if len(text) > max_chars:
        raise ValueError("context budget exceeded; request smaller explicit ranges, do not silently truncate")
    if digest(scoped(root,p["paper"])) != p["hashes"][p["paper"]]:
        raise ValueError("manuscript changed during context extraction")
    return {"task": task_id, "paper": p["paper"], "sha256": p["hashes"][p["paper"]],
            "start": start, "end": end, "text": text, "chars": len(text),
            "sources": {k:p["hashes"][k] for k in p["sources"]}}


def manuscript_anchor(root, paper, row):
    lines = scoped(root, paper).read_text(encoding="utf-8").splitlines()
    lo, hi = row["start"], row["end"]
    if type(lo) is not int or type(hi) is not int or not 1 <= lo <= hi <= len(lines) or hi-lo > MAX_LINES:
        raise ValueError("invalid manuscript anchor")
    excerpt = " ".join(nonempty(row["excerpt"], "manuscript excerpt").split())
    if len(excerpt) < 8 or excerpt not in " ".join(" ".join(lines[lo-1:hi]).split()):
        raise ValueError("manuscript excerpt not present")
    return lo, hi


def validate(root, ledger, final=False):
    root = Path(root).resolve()
    p = ledger["plan"]
    expected = plan(root, p["paper"], p["sources"], p["mode"], p["domain"], p["author"])
    if p != expected:
        raise ValueError("stale or altered review plan")
    if ledger.get("schema") != 1:
        raise ValueError("review schema")
    tasks = {r["id"]: r for r in p["tasks"]}
    segs = {r["id"]: r for r in p["segments"]}
    covered, missing = {}, []
    critics, cutoffs = set(), set()
    for c in ledger["coverage"]:
        task = c["task"]
        if task not in tasks or task in covered:
            raise ValueError("unknown or duplicate task")
        critic = ident(c["critic"], "critic")
        if critic == p["author"]:
            raise ValueError("critic cannot be author")
        if c["state"] not in ("checked", "unavailable", "not_applicable"):
            raise ValueError("invalid coverage state")
        nonempty(c["reason"], "coverage rationale")
        audit = ident(c["checked_by"], "coverage verifier")
        if audit in (critic, p["author"]):
            raise ValueError("coverage requires separate verifier")
        nonempty(c["audit_reason"], "coverage verification rationale")
        critics.add(critic)
        # Search coverage is transparent, not equated to comprehensive novelty.
        if tasks[task]["role"] in ("novelty", "baseline"):
            if c.get("scope") not in ("external", "supplied_only", "not_searched"):
                raise ValueError("search scope required")
            if c["state"] == "checked" and c["scope"] == "external":
                if not isinstance(c.get("search_log"), list) or not c["search_log"]:
                    raise ValueError("external search requires actual query/results")
                for q in c["search_log"]:
                    for k in ("query", "cutoff", "result"):
                        nonempty(q[k], k)
                    cutoff = date.fromisoformat(q["cutoff"])
                    if cutoff.isoformat() != q["cutoff"]:
                        raise ValueError("cutoff must be ISO YYYY-MM-DD")
                    cutoffs.add(cutoff)
                    if q["result"] not in ("found", "empty", "failed"):
                        raise ValueError("invalid search outcome")
                    if q["result"] == "found":
                        nonempty(q["source_id"], "stable source identifier")
                        published = date.fromisoformat(q["published"])
                        if published.isoformat() != q["published"] or published >= cutoff:
                            raise ValueError("prior source must predate cutoff")
                        if q["comparison"] not in ("comparable", "incompatible", "uncertain"):
                            raise ValueError("invalid prior comparison status")
                        nonempty(q["conditions"], "prior work operating conditions and comparison")
                        a = q["anchor"]
                        if a["path"] not in p["sources"] or not a["path"].startswith("evidence/"):
                            raise ValueError("search result must anchor approved primary source")
                        source_anchor(root, a)
                if not any(q["result"] == "found" for q in c["search_log"]):
                    missing.append(task + ": no usable external result")
            elif c["state"] == "checked":
                missing.append(task + ": restricted search")
        if c["state"] == "unavailable":
            missing.append(task)
        # Global novelty/citation/cross-section/logic cannot simply be N/A.
        if c["state"] == "not_applicable" and tasks[task]["role"] not in ("math", "experiment", "visual", "domain"):
            raise ValueError("mandatory check cannot be not_applicable")
        covered[task] = critic
    if len(cutoffs) > 1:
        raise ValueError("inconsistent novelty/baseline cutoff")
    if set(covered) != set(tasks):
        raise ValueError("incomplete review coverage")
    meta = ident(ledger["meta_reviewer"], "meta reviewer")
    if meta in {p["author"], *critics}:
        raise ValueError("meta-reviewer must be separate from author and critics")
    nonempty(ledger["meta_summary"], "meta review synthesis")
    findings = {}
    for f in ledger["findings"]:
        fid = nonempty(f["id"], "finding ID")
        if fid in findings or f["task"] not in tasks or f["priority"] not in PRIORITY:
            raise ValueError("duplicate/invalid finding")
        for k in ("issue", "consequence", "repair"):
            nonempty(f[k], k)
        lo, hi = manuscript_anchor(root, p["paper"], f["anchor"])
        seg = tasks[f["task"]]["segment"]
        if seg != "ALL" and not (segs[seg]["start"] <= lo <= hi <= segs[seg]["end"]):
            raise ValueError("finding outside assigned segment")
        v = f["verification"]
        verifier = ident(v["by"], "independent verifier")
        if verifier in (p["author"], covered[f["task"]]):
            raise ValueError("self verification")
        if v["verdict"] not in ("confirmed", "refuted", "inconclusive"):
            raise ValueError("invalid verification verdict")
        nonempty(v["reason"], "verification rationale")
        if not isinstance(v["sources"], list) or not isinstance(v["checks"], list):
            raise ValueError("verification evidence lists required")
        for a in v["sources"]:
            if a["path"] not in p["sources"]:
                raise ValueError("source not in approved plan")
            source_anchor(root, a)
        for chk in v["checks"]:
            if chk["path"] not in p["sources"]:
                raise ValueError("check input not in approved plan")
            if evaluate(load_json(scoped(root, chk["path"]))) != chk["result"]:
                raise ValueError("check receipt not reproducible")
        if f["status"] not in ("open", "resolved", "dismissed"):
            raise ValueError("invalid issue status")
        if f["status"] == "dismissed" and (v["verdict"] != "refuted" or not (v["sources"] or v["checks"] or v.get("manuscript_counterevidence"))):
            raise ValueError("dismissal needs grounded refutation")
        if v.get("manuscript_counterevidence"):
            manuscript_anchor(root, p["paper"], v["manuscript_counterevidence"])
        if f["status"] == "resolved":
            # Recheck current corrected text and justify using independent evidence.
            if v["verdict"] != "refuted" or not (v["sources"] or v["checks"] or v.get("manuscript_counterevidence")):
                raise ValueError("resolution requires independent current evidence refuting the original defect")
        if f["status"] == "open" and v["verdict"] == "refuted":
            raise ValueError("refuted finding must be dismissed or resolved")
        findings[fid] = f
    severe = sorted(k for k, f in findings.items() if f["priority"] in ("P0","P1") and f["status"] == "open")
    residual = sorted(k for k, f in findings.items() if f["status"] == "open")
    history = ledger.get("history", [])
    if not isinstance(history, list):
        raise ValueError("history must be a list of immutable ledger references")
    if final:
        previous = None
        for entry in history:
            oldpath = scoped(root, entry["path"])
            if digest(oldpath) != entry["sha256"]:
                raise ValueError("stale history ledger")
            old = load_json(oldpath)
            validate(root, old)
            if old["plan"]["paper"] == p["paper"]:
                raise ValueError("history must use immutable manuscript snapshots")
            if previous is not None:
                compare(root, previous, old)
            previous = old
        if previous is not None:
            compare(root, previous, ledger)
        if p["paper"] != "final/paper.tex" or not FINAL_SOURCES <= set(p["sources"]):
            raise ValueError("final ledger requires final manuscript and current core evidence")
        if p["mode"] == "fast" or p["unresolved_includes"] or missing or severe:
            raise ValueError(f"draft only: missing={missing}, severe={severe}, fast/include={p['mode'] == 'fast' or p['unresolved_includes']}")
    if plan(root, p["paper"], p["sources"], p["mode"], p["domain"], p["author"]) != p:
        raise ValueError("inputs changed during review")
    return {"tasks": len(tasks), "findings": len(findings), "open_severe": severe,
            "open_findings": residual, "limitations": missing, "mode": p["mode"],
            "scope": "declared coverage/traceability only; no scientific certification"}


def compare(root, before, after):
    a, b = validate(root, before), validate(root, after)
    p, q = before["plan"], after["plan"]
    if (p["mode"], p["domain"], p["author"]) != (q["mode"], q["domain"], q["author"]):
        raise ValueError("revision review scope mismatch")
    new_limits = set(b["limitations"]) - set(a["limitations"])
    old = {f["id"]: f for f in before["findings"]}
    new = {f["id"]: f for f in after["findings"]}
    if not set(old) <= set(new):
        raise ValueError("finding disappeared; preserve ID and disposition")
    for fid, f in old.items():
        if f["issue"] != new[fid]["issue"] or PRIORITY[new[fid]["priority"]] > PRIORITY[f["priority"]]:
            raise ValueError("existing finding rewritten or downgraded")
    introduced = set(b["open_severe"]) - set(a["open_severe"])
    if not {x for x in p["sources"] if x.startswith(("inputs/", "evidence/"))} <= set(q["sources"]):
        raise ValueError("revision dropped primary evidence")
    closed = {k for k in a["open_findings"] if new[k]["status"] != "open"}
    return {"decision": "KEEP_REVIEWED_DRAFT" if closed and not introduced and not new_limits else "STOP_OR_REPAIR",
            "closed": sorted(closed), "new_severe": sorted(introduced), "new_limitations": sorted(new_limits),
            "remaining_severe": b["open_severe"], "note": "No score threshold; final approval is separate."}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("plan", "context", "verify", "compare"))
    p.add_argument("--workspace", type=Path, required=True)
    p.add_argument("--paper", default="final/paper.tex")
    p.add_argument("--source", action="append", default=[])
    p.add_argument("--mode", choices=MODES, default="standard")
    p.add_argument("--domain", choices=DOMAINS, default="general")
    p.add_argument("--author", default="author")
    p.add_argument("--ledger", type=Path)
    p.add_argument("--before", type=Path)
    p.add_argument("--plan", type=Path)
    p.add_argument("--task")
    p.add_argument("--start", type=int)
    p.add_argument("--end", type=int)
    p.add_argument("--max-chars", type=int, default=12000)
    p.add_argument("--final", action="store_true")
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    try:
        if a.action == "plan":
            result = plan(a.workspace, a.paper, a.source, a.mode, a.domain, a.author)
        elif a.action == "context":
            result = context_slice(a.workspace, load_json(a.plan), a.task, a.start, a.end, a.max_chars)
        elif a.action == "verify":
            result = validate(a.workspace, load_json(a.ledger), final=a.final)
        else:
            result = compare(a.workspace, load_json(a.before), load_json(a.ledger))
        if a.out:
            atomic_json(a.out, result)
        print(json.dumps(result, indent=2))
        return 0
    except (OSError, ValueError, TypeError, KeyError, AttributeError, TimeoutError, subprocess.TimeoutExpired, ZeroDivisionError) as exc:
        print(f"BLOCK: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
