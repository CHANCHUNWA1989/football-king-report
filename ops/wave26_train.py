import json,sys
from ops.wave26_features import build
from ops.wave24_temporal_split import split
from ops.wave24_metrics import evaluate

def run(kind):
    g=split("research/wave24_history")
    rows=build(g["train"]+g["validation"])
    t=[r for r in rows if r[0]<"2019-07-01"]
    v=[r for r in rows if r[0]>="2019-07-08"]
    assert len(t)==7304 and len(v)==1741
    results=[]
    for size in ((7,15,31) if kind=="lightgbm" else (3,5,7)):
        for trees in (50,100,200):
            if kind=="lightgbm":
                from lightgbm import LGBMClassifier
                m=LGBMClassifier(objective="multiclass",num_leaves=size,n_estimators=trees,learning_rate=.03,min_child_samples=50,random_state=42,n_jobs=1,verbosity=-1,deterministic=True,force_col_wise=True)
            else:
                from catboost import CatBoostClassifier
                m=CatBoostClassifier(loss_function="MultiClass",depth=size,iterations=trees,learning_rate=.03,random_seed=42,thread_count=1,verbose=False,allow_writing_files=False)
            m.fit([r[1] for r in t],[r[2] for r in t])
            assert list(m.classes_)==[0,1,2]
            p=m.predict_proba([r[1] for r in v])
            results.append({"size":size,"trees":trees,"metrics":evaluate((tuple(map(float,q)),r[2]) for q,r in zip(p,v))})
    return {"model":kind,"features":19,"candidates":results,"selected":min(results,key=lambda c:c["metrics"]["log_loss"]),"reserved_holdout_used":False,"availability_verified":False,"production_gate":"HOLD"}
if __name__=="__main__":
    assert sys.argv[1] in ("lightgbm","catboost")
    print(json.dumps(run(sys.argv[1]),indent=2,allow_nan=False))
