"""Controlled helper benchmark: gold-free declared extraction; not an LLM benchmark."""
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"skills/content-refinement-agent/scripts"))
import scientific_audit as sa
from math_audit import evaluate

def anchor(line,text):
    return {"start":line,"end":line,"excerpt":text}

def quantity(id,line,text,value,unit="count",condition="test-a",known=True):
    return {"id":id,"anchor":anchor(line,text),"kind":"quantity","metric":"sample count" if unit=="count" else "latency",
            "population":"cohort A","conditions":{"setting":condition},"scope_known":known,"value":value,"unit":unit}

def const(x): return {"const":str(x)}
X={"var":"x"}
def op(o,a,b): return {"op":o,"args":[a,b]}

def spec(lhs,rhs,points=("0","1"),relation="eq"):
    return {"variables":["x"],"lhs":lhs,"rhs":rhs,"relation":relation,"domain":{"x":["0","2"]},
            "points":[{"x":x} for x in points]}

def cases():
    def cross(a,b,ua="count",ub="count",cond="test-a",known=True):
        s,t=f"Reported quantity is {a} {ua}.",f"Reported quantity is {b} {ub}."
        return [s,t],[quantity("a",1,s,a,ua),quantity("b",2,t,b,ub,cond,known)]
    for name, args, expected in [
        ("same_condition_mismatch",("80","90"),"cross_section_conflict"),
        ("same_quantity",("80","80"),None),
        ("different_conditions",("80","90","count","count","test-b"),None),
        ("unknown_conditions",("80","90","count","count","test-a",False),None),
        ("equivalent_time_units",("1","1000","s","ms"),None),
        ("inequivalent_time_units",("1","500","s","ms"),"cross_section_conflict"),
    ]:
        lines,claims=cross(*args)
        yield name,lines,{"claims":claims,"partitions":[],"math":[]},expected
    for n, expected in [("70","partition_count_conflict"),("80",None)]:
        lines=["The total includes 100 samples.","The training partition has 20 samples.",f"The test partition has {n} samples."]
        claims=[quantity("total",1,lines[0],"100",condition="total"),quantity("train",2,lines[1],"20",condition="train"),
                quantity("test",3,lines[2],n,condition="test")]
        yield "partition_"+n,lines,{"claims":claims,"partitions":[{"id":"split","anchor":anchor(1,lines[0]),
               "total":"total","parts":["train","test"],"disjoint_exhaustive":True}],"math":[]},expected
    for name,s,expected in [
        ("identity",spec(op("pow",op("add",X,const(1)),2),op("add",op("add",op("pow",X,2),op("mul",const(2),X)),const(1))),None),
        ("false_equality",spec(op("pow",X,2),X,("0","1","2")),"counterexample"),
        ("sampling_not_proof",spec(op("pow",X,2),X),"unverified"),
        ("false_bound",spec(X,const(1),("2",),"le"),"counterexample"),
    ]:
        line="The following synthetic polynomial statement is claimed."
        yield name,[line],{"claims":[],"partitions":[],"math":[{"id":"m","anchor":anchor(1,line),"spec":s,"receipt":evaluate(s)}]},expected

def run():
    results=[]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for name,lines,audit,expected in cases():
            (root/"paper.txt").write_text("\n".join(lines))
            found,_,_=sa.candidates(root,{"plan":{"paper":"paper.txt"}},audit)
            observed=[v["kind"] for v in found.values()]
            ok=observed==([expected] if expected else [])
            results.append({"case":name,"expected":expected,"observed":observed,"pass":ok})
    return {"cases":results,"passed":sum(r["pass"] for r in results),"total":len(results),
            "scope":"synthetic inputs with declared extraction; neither V2.2 model quality nor SPOT review performance"}
if __name__=="__main__":
    data=run()
    print(json.dumps(data,indent=2))
    sys.exit(data["passed"]!=data["total"])
