"""Research calibration; no reserved archive access."""
import json
from collections import defaultdict
from ops.wave24_temporal_split import split
from ops.wave25_decay_training import fit
from ops.wave24_poisson_baseline import predict
from ops.wave24_metrics import evaluate

def adjust(p,t):
    q=[max(v,1e-15)**(1/t) for v in p]
    return tuple(v/sum(q) for v in q)

def run():
    g=split("research/wave24_history")
    model=fit(g["train"],365)
    groups=defaultdict(lambda:[[],[]])
    for d,l,h,a,hg,ag in g["validation"]:
        groups[l][int(d>="2020-01-01")].append((predict(model,l,h,a),0 if hg>ag else 1 if hg==ag else 2))
    out={}
    for l,(early,late) in sorted(groups.items()):
        assert early and late
        def metrics(rows,t):
            return evaluate((adjust(p,t),y) for p,y in rows)
        grid=(.75,.9,1.,1.1,1.25,1.5)
        t=min(grid,key=lambda t:metrics(early,t)["log_loss"])
        out[l]={"temperature":t,"fit_n":len(early),"evaluation_n":len(late),"baseline":metrics(late,1.),"calibrated":metrics(late,t)}
    return {"leagues":out,"reserved_holdout_used":False,"research_only":True,"production_gate":"HOLD"}
if __name__=="__main__":
    print(json.dumps(run(),allow_nan=False))
