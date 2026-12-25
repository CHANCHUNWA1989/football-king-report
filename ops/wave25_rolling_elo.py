"""Date-only rolling validation with conservative seven-day result delay."""
import json
from datetime import date,timedelta
from collections import defaultdict,deque
from itertools import groupby
from ops.wave24_temporal_split import split
from ops.wave24_elo_baseline import predict,fit
from ops.wave24_metrics import evaluate

def run():
    g=split("research/wave24_history")
    ratings=fit(g["train"])
    frozen=dict(ratings)
    pending=deque()
    records=[]
    baseline=[]
    for day,batch in groupby(sorted(g["validation"]),key=lambda r:r[0]):
        now=date.fromisoformat(day)
        while pending and pending[0][0]<=now:
            _,delta=pending.popleft()
            for key,v in delta.items(): ratings[key]=ratings.get(key,1500)+v
        delta=defaultdict(float)
        for _,l,h,a,hg,ag in batch:
            p=predict(ratings,l,h,a)
            y=0 if hg>ag else 1 if hg==ag else 2
            records.append((p,y))
            baseline.append((predict(frozen,l,h,a),y))
            change=20*((1 if y==0 else .5 if y==1 else 0)-p[0]-.5*p[1])
            delta[l,h]+=change;delta[l,a]-=change
        pending.append((now+timedelta(days=7),dict(delta)))
    return {"rolling":evaluate(records),"frozen":evaluate(baseline),"delay_days":7,"availability_verified":False,"reserved_holdout_used":False,"research_only":True,"production_gate":"HOLD"}
if __name__=="__main__":
    print(json.dumps(run(),allow_nan=False,indent=2))
