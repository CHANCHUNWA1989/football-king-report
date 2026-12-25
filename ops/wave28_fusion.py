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

def records_base():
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
    return g,records

from ops.wave26_features import build as build26
from ops.wave27_features import build as build27
from catboost import CatBoostClassifier
from lightgbm import LGBMClassifier
def ml(g,build,m):
    rows=build(g["train"]+g["validation"])
    t=[r for r in rows if r[0]<"2019-07-01"]
    v=[r for r in rows if r[0]>="2019-07-08"]
    assert len(t)==7304 and len(v)==1741
    m.fit([r[1] for r in t],[r[2] for r in t])
    assert list(m.classes_)==[0,1,2]
    return [(tuple(map(float,p)),r[2]) for p,r in zip(m.predict_proba([r[1] for r in v]),v)]
def run():
    g,base=records_base()
    c=ml(g,build27,CatBoostClassifier(loss_function="MultiClass",depth=5,iterations=200,learning_rate=.03,random_seed=42,thread_count=1,verbose=False,allow_writing_files=False))
    l=ml(g,build26,LGBMClassifier(objective="multiclass",num_leaves=7,n_estimators=100,learning_rate=.03,min_child_samples=50,random_state=42,n_jobs=1,verbosity=-1,deterministic=True,force_col_wise=True))
    assert len(base)==len(c)==len(l)==1741
    rows=[]
    for (e,p,y),(a,ya),(b,yb) in zip(base,c,l):
        assert y==ya==yb
        rows.append(((a,b,e,p),y))
    # Selection on early validation dates only, evaluation on later dates.
    dates=[r[0] for r in sorted(g["validation"])]
    cut=next(i for i,d in enumerate(dates) if d>="2020-01-01")
    def score(w,temp,subset):
        def probs(ps):
            q=[sum(w[k]*ps[k][j] for k in range(4))**(1/temp) for j in range(3)]
            return tuple(x/sum(q) for x in q)
        return evaluate((probs(ps),y) for ps,y in subset)
    best=None
    n=0
    for a in range(11):
        for b in range(11-a):
            for e in range(11-a-b):
                w=(a/10,b/10,e/10,(10-a-b-e)/10)
                for temp in (.9,1.,1.1):
                    m=score(w,temp,rows[:cut]); n+=1
                    if best is None or m["log_loss"]<best["selection"]["log_loss"]:
                        best={"weights":w,"temperature":temp,"selection":m}
    best["later_validation"]=score(best["weights"],best["temperature"],rows[cut:])
    return {"order":["catboost27","lightgbm26","elo","poisson"],"candidates":n,"selected":best,"later_catboost":score((1,0,0,0),1,rows[cut:]),"later_original_ensemble":score((0,0,.8,.2),1,rows[cut:]),"reserved_holdout_used":False,"availability_verified":False,"research_only":True,"production_gate":"HOLD"}
if __name__=="__main__":
    print(json.dumps(run(),allow_nan=False,indent=2))
