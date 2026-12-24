"""Monthly expanding-window validation, date-only availability assumption."""
import json
from itertools import groupby
from datetime import date,timedelta
from collections import defaultdict
from ops.wave24_temporal_split import split
from ops.wave25_decay_training import fit
from ops.wave24_poisson_baseline import predict
from ops.wave24_metrics import evaluate

def run():
    g=split("research/wave24_history")
    history=g["train"]+g["validation"]
    records=defaultdict(list)
    folds=[]
    for month,batch in groupby(sorted(g["validation"]),key=lambda r:r[0][:7]):
        batch=list(batch)
        cutoff=date.fromisoformat(month+"-01")-timedelta(days=7)
        train=[r for r in history if date.fromisoformat(r[0])<cutoff]
        models={str(h):fit(train,h) for h in (None,365)}
        freq=defaultdict(lambda:[1,1,1])
        for _,l,h,a,hg,ag in train:
            freq[l][0 if hg>ag else 1 if hg==ag else 2]+=1
        for _,l,h,a,hg,ag in batch:
            y=0 if hg>ag else 1 if hg==ag else 2
            for name,m in models.items():
                records[name].append((predict(m,l,h,a),y))
            f=freq[l]
            records["league_frequency"].append((tuple(x/sum(f) for x in f),y))
        folds.append({"month":month,"train_n":len(train),"validation_n":len(batch),"cutoff":cutoff.isoformat()})
    return {"scores":{k:evaluate(v) for k,v in records.items()},"folds":folds,"reserved_holdout_used":False,"availability_verified":False,"research_only":True,"production_gate":"HOLD"}
if __name__=="__main__":
    print(json.dumps(run(),allow_nan=False,indent=2))
