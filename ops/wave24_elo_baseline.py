"""Research Elo; fixed parameters, frozen holdout ratings."""
import json
from collections import defaultdict
from itertools import groupby
from ops.wave24_temporal_split import split
from ops.wave24_metrics import evaluate

def predict(ratings,l,h,a):
    diff=ratings.get((l,h),1500)-ratings.get((l,a),1500)+60
    w=10**(diff/400)
    d=.7*w**.5
    z=w+d+1
    return w/z,d/z,1/z

def fit(rows):
    ratings={}
    for _,batch in groupby(sorted(rows),key=lambda r:r[0]):
        delta=defaultdict(float)
        for _,l,h,a,hg,ag in batch:
            p=predict(ratings,l,h,a)
            actual=1 if hg>ag else .5 if hg==ag else 0
            change=20*(actual-p[0]-.5*p[1])
            delta[l,h]+=change
            delta[l,a]-=change
        for key,v in delta.items():
            ratings[key]=ratings.get(key,1500)+v
    return ratings

def run(root):
    g=split(root)
    ratings=fit(g["train"])
    scores={}
    for key in ("validation","test"):
        scores[key]=evaluate((predict(ratings,l,h,a),0 if hg>ag else 1 if hg==ag else 2) for _,l,h,a,hg,ag in g[key])
    return {"scores":scores,"teams":len(ratings),"research_only":True,"availability_verified":False,"production_gate":"HOLD"}
if __name__=="__main__":
    print(json.dumps(run("research/wave24_history"),allow_nan=False,indent=2))
