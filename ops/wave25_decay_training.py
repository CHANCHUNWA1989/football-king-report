"""Validation-only recency tuning; reserved 2021-22 archive never read."""
import math,json
from datetime import date
from collections import defaultdict
from ops.wave24_temporal_split import split
from ops.wave24_poisson_baseline import predict
from ops.wave24_metrics import evaluate

def fit(rows,half):
    end=max(date.fromisoformat(r[0]) for r in rows)
    leagues=defaultdict(lambda:[0.,0.,0.])
    teams=defaultdict(lambda:[0.,0.,0.])
    for day,l,h,a,hg,ag in rows:
        w=1. if half is None else 2**(-(end-date.fromisoformat(day)).days/half)
        v=leagues[l]
        v[0]+=w;v[1]+=w*hg;v[2]+=w*ag
        for t,g,c in ((h,hg,ag),(a,ag,hg)):
            v=teams[l,t]
            v[0]+=w;v[1]+=w*g;v[2]+=w*c
    return dict(leagues),dict(teams)

def run():
    g=split("research/wave24_history")
    results=[]
    for half in (None,90,180,365,730):
        model=fit(g["train"],half)
        scores=evaluate((predict(model,l,h,a),0 if hg>ag else 1 if hg==ag else 2) for _,l,h,a,hg,ag in g["validation"])
        results.append({"half_life_days":half,"metrics":scores})
    return {"candidates":results,"selected":min(results,key=lambda x:x["metrics"]["log_loss"]),"train_n":len(g["train"]),"validation_n":len(g["validation"]),"reserved_holdout_used":False,"research_only":True,"production_gate":"HOLD"}
if __name__=="__main__":
    print(json.dumps(run(),allow_nan=False,indent=2))
