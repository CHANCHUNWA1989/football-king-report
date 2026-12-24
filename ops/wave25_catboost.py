"""Research-only CatBoost on identical causal features."""
import json
from catboost import CatBoostClassifier
from ops.wave24_temporal_split import split
from ops.wave25_ml_features import build
from ops.wave24_metrics import evaluate

def run():
    g=split("research/wave24_history")
    rows=build(g["train"]+g["validation"])
    train=[r for r in rows if r[0]<"2019-07-01"]
    valid=[r for r in rows if r[0]>="2019-07-08"]
    assert len(train)==7304 and len(valid)==1741
    candidates=[]
    for depth in (3,5,7):
        for trees in (50,100,200):
            m=CatBoostClassifier(loss_function="MultiClass",depth=depth,iterations=trees,learning_rate=.03,random_seed=42,thread_count=1,verbose=False,allow_writing_files=False)
            m.fit([r[1] for r in train],[r[2] for r in train])
            assert list(m.classes_)==[0,1,2]
            p=m.predict_proba([r[1] for r in valid])
            scores=evaluate((tuple(float(v) for v in q),r[2]) for q,r in zip(p,valid))
            candidates.append({"depth":depth,"trees":trees,"metrics":scores})
    return {"candidates":candidates,"selected":min(candidates,key=lambda c:c["metrics"]["log_loss"]),"reserved_holdout_used":False,"availability_verified":False,"research_only":True,"production_gate":"HOLD"}
if __name__=="__main__":
    print(json.dumps(run(),allow_nan=False,indent=2))
