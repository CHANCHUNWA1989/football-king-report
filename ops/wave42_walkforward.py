import json
from datetime import date,timedelta
from catboost import CatBoostClassifier
from ops.wave27_features import build
from ops.wave24_temporal_split import split
from ops.wave24_metrics import evaluate

def run():
    g=split("research/wave24_history")
    raw=sorted(g["train"]+g["validation"])
    features=build(raw)
    assert len(raw)==len(features)
    rows=[]
    for r,f in zip(raw,features):
        assert r[0]==f[0] and f[2]==(0 if r[4]>r[5] else 1 if r[4]==r[5] else 2)
        rows.append((r[0],r[1],f[1],f[2]))
    out={}
    for start,end in (("2019-07-08","2020-01-01"),("2020-01-01","2020-09-01")):
        cutoff=(date.fromisoformat(start)-timedelta(days=7)).isoformat()
        train=[r for r in rows if r[0]<cutoff]
        val=[r for r in rows if start<=r[0]<end]
        def fit(rs):
            m=CatBoostClassifier(loss_function="MultiClass",depth=5,iterations=200,learning_rate=.03,random_seed=42,thread_count=1,verbose=False,allow_writing_files=False)
            m.fit([r[2] for r in rs],[r[3] for r in rs])
            assert list(m.classes_)==[0,1,2]
            return m
        global_model=fit(train)
        result={}
        for l in sorted(set(r[1] for r in val)):
            t=[r for r in train if r[1]==l]
            v=[r for r in val if r[1]==l]
            local=fit(t)
            def score(m):
                return evaluate((tuple(map(float,p)),r[3]) for p,r in zip(m.predict_proba([r[2] for r in v]),v))
            result[l]={"train_n":len(t),"validation_n":len(v),"global":score(global_model),"local":score(local)}
        out[start]=result
    return {"windows":out,"reserved_holdout_used":False,"availability_verified":False,"research_only":True,"production_gate":"HOLD"}
if __name__=="__main__": print(json.dumps(run(),allow_nan=False))
