"""Compare independent, evidence-anchored verdicts; agreement is not validation."""
import deep_review as dr

def compare(root, plan, first, second):
    if dr.digest(dr.scoped(root,plan["paper"])) != plan["hashes"][plan["paper"]]:
        raise ValueError("stale review plan")
    if first["paper_sha256"] != plan["hashes"][plan["paper"]] or second["paper_sha256"] != first["paper_sha256"]:
        raise ValueError("review snapshots differ")
    a,b=dr.ident(first["model"],"model A"),dr.ident(second["model"],"model B")
    if a==b:
        raise ValueError("cross-model comparison requires distinct declared models")
    def index(arm):
        out={}
        for f in arm["findings"]:
            key=dr.ident(f["id"],"candidate ID")
            if key in out or f["verdict"] not in ("confirmed","refuted","inconclusive"):
                raise ValueError("duplicate/invalid verdict")
            dr.manuscript_anchor(root,plan["paper"],f["anchor"])
            dr.nonempty(f["reason"],"reason")
            out[key]=f
        return out
    x,y=index(first),index(second)
    results=[]
    for k in sorted(set(x)|set(y)):
        lhs,rhs=x.get(k),y.get(k)
        agreed=lhs and rhs and lhs["verdict"]==rhs["verdict"] and lhs["anchor"]==rhs["anchor"]
        results.append({"id":k,"model_a":lhs,"model_b":rhs,"disposition":"agreement_needs_evidence" if agreed else "inconclusive"})
    return {"models":[a,b],"results":results,"scope":"Declared model identities are not authenticated; no automatic resolution."}
