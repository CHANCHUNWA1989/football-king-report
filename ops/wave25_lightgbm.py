"""Research-only validation grid; reserved archive not read."""
import json
from lightgbm import LGBMClassifier
from ops.wave24_temporal_split import split
from ops.wave25_ml_features import build
from ops.wave24_metrics import evaluate

def run():
    g=split("research/wave24_history")
    rows=build(g["train"]+g["validation"])
    train=[r for r in rows if r[0]<"2019-07-01"]
    valid=[r for r in rows if r[0]>="2019-07-08"]
    assert len(train)==7304 and len(valid)==1741
    x=[r[1] for r in train]; y=[r[2] for r in train]
    candidates=[]
    for leaves in (7,15,31):
        for trees in (50,100,200):
            m=LGBMClassifier(objective="multiclass",num_leaves=leaves,n_estimators=trees,learning_rate=.03,min_child_samples=50,random_state=42,n_jobs=1,verbosity=-1,deterministic=True,force_col_wise=True)
            m.fit(x,y)
            assert list(m.classes_)==[0,1,2]
            p=m.predict_proba([r[1] for r in valid])
            scores=evaluate((tuple(float(v) for v in q),r[2]) for q,r in zip(p,valid))
            candidates.append({"leaves":leaves,"trees":trees,"metrics":scores})
    return {"candidates":candidates,"selected":min(candidates,key=lambda c:c["metrics"]["log_loss"]),"reserved_holdout_used":False,"availability_verified":False,"research_only":True,"production_gate":"HOLD"}
if __name__=="__main__":
    print(json.dumps(run(),allow_nan=False,indent=2))
