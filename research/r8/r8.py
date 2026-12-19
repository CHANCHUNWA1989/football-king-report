"""R8 offline chronological evaluation. Research only, no training or live betting."""
from math import log, fsum, isfinite

def validate(rows):
    if not isinstance(rows,list) or not rows: raise ValueError("empty")
    seen=set()
    for r in rows:
        if not isinstance(r,dict): raise ValueError("row")
        for k in ("match_id","predicted_at","kickoff","settled_at","p_home","p_draw","p_away","result"):
            if k not in r: raise ValueError("missing "+k)
        if not isinstance(r["match_id"],str) or not r["match_id"] or r["match_id"] in seen:
            raise ValueError("duplicate/id")
        seen.add(r["match_id"])
        t=[r[k] for k in ("predicted_at","kickoff","settled_at")]
        if any(type(x) is not int for x in t) or not t[0]<t[1]<t[2]:
            raise ValueError("leakage/timestamps")
        p=[r[k] for k in ("p_home","p_draw","p_away")]
        if any(type(x) not in (float,int) or not isfinite(x) or not 0<=x<=1 for x in p) or abs(fsum(p)-1)>1e-9:
            raise ValueError("probabilities")
        if r["result"] not in ("home","draw","away"): raise ValueError("result")
    return sorted(rows,key=lambda r:(r["kickoff"],r["match_id"]))

def evaluate(rows, minimum=30):
    rows=validate(rows)
    if type(minimum) is not int or minimum<2: raise ValueError("minimum")
    scores=[]; losses=[]
    for r in rows:
        p=[r["p_home"],r["p_draw"],r["p_away"]]
        y=[int(r["result"]==s) for s in ("home","draw","away")]
        scores.append(fsum((a-b)**2 for a,b in zip(p,y))/3)
        losses.append(-log(max(p[y.index(1)],1e-15)))
    return dict(status="RESEARCH_ONLY" if len(rows)>=minimum else "HOLD",
                production_gate="HOLD",production_recommendations="DISABLED",
                n=len(rows),brier=fsum(scores)/len(scores),
                log_loss=fsum(losses)/len(losses),
                first_kickoff=rows[0]["kickoff"],last_kickoff=rows[-1]["kickoff"])

def forward_splits(rows, min_train=30, test_size=10):
    rows=validate(rows)
    if any(type(x) is not int or x<1 for x in (min_train,test_size)):
        raise ValueError("split")
    for cut in range(min_train,len(rows),test_size):
        train=rows[:cut]
        test=rows[cut:cut+test_size]
        # The entire training set must be settled before the earliest test prediction.
        if max(r["settled_at"] for r in train)>=min(r["predicted_at"] for r in test):
            raise ValueError("leakage/split")
        yield train,test
