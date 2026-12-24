"""Validation blend selection; no reserved holdout evaluation."""
import json
from datetime import date,timedelta
from collections import defaultdict,deque
from itertools import groupby
from ops.wave24_temporal_split import split
from ops.wave24_elo_baseline import fit as elo_fit,predict as elo_predict
from ops.wave25_decay_training import fit as decay_fit
from ops.wave24_poisson_baseline import predict as poisson_predict
from ops.wave24_metrics import evaluate

def run():
    g=split("research/wave24_history")
    ratings=elo_fit(g["train"])
    model=decay_fit(g["train"],365)
    pending=deque()
    records=[]
    for day,batch in groupby(sorted(g["validation"]),key=lambda r:r[0]):
        now=date.fromisoformat(day)
        while pending and pending[0][0]<=now:
            _,delta=pending.popleft()
            for key,v in delta.items(): ratings[key]=ratings.get(key,1500)+v
        delta=defaultdict(float)
        for _,l,h,a,hg,ag in batch:
            p=elo_predict(ratings,l,h,a)
            q=poisson_predict(model,l,h,a)
            y=0 if hg>ag else 1 if hg==ag else 2
            records.append((p,q,y))
            change=20*((1 if y==0 else .5 if y==1 else 0)-p[0]-.5*p[1])
            delta[l,h]+=change;delta[l,a]-=change
        pending.append((now+timedelta(days=7),dict(delta)))
    candidates=[]
    for k in range(21):
        w=k/20
        scores=evaluate((tuple(w*a+(1-w)*b for a,b in zip(p,q)),y) for p,q,y in records)
        candidates.append({"elo_weight":w,"poisson_weight":1-w,"metrics":scores})
    return {"candidates":candidates,"selected":min(candidates,key=lambda x:x["metrics"]["log_loss"]),"reserved_holdout_used":False,"availability_verified":False,"research_only":True,"production_gate":"HOLD"}
if __name__=="__main__":
    print(json.dumps(run(),allow_nan=False,indent=2))
