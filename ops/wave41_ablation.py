import json
from catboost import CatBoostClassifier
from ops.wave27_features import build
from ops.wave24_temporal_split import split
from ops.wave24_metrics import evaluate

def run():
    g=split("research/wave24_history")
    rows=build(g["train"]+g["validation"])
    t=[r for r in rows if r[0]<"2019-07-01"]
    v=[r for r in rows if r[0]>="2019-07-08"]
    assert len(t)==7304 and len(v)==1741 and all(len(r[1])==34 for r in rows)
    groups={"all":range(34),"first19":range(19),"without_first8":range(8,34),"without_venue_block":[*range(8),*range(16,34)],"without_rating_block":[*range(16),*range(19,34)],"without_recent_weighted": [*range(19),*range(31,34)],"without_league_block":range(31)}
    out={}
    for name,idx in groups.items():
        def x(rs): return [[r[1][i] for i in idx] for r in rs]
        m=CatBoostClassifier(loss_function="MultiClass",depth=5,iterations=200,learning_rate=.03,random_seed=42,thread_count=1,verbose=False,allow_writing_files=False)
        m.fit(x(t),[r[2] for r in t])
        assert list(m.classes_)==[0,1,2]
        p=m.predict_proba(x(v))
        out[name]={"features":len(idx),"metrics":evaluate((tuple(map(float,q)),r[2]) for q,r in zip(p,v))}
    return {"results":out,"reserved_holdout_used":False,"research_only":True,"production_gate":"HOLD"}
if __name__=="__main__": print(json.dumps(run(),allow_nan=False))
