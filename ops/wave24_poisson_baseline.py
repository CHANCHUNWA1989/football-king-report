"""Offline date-split baseline, not a production forecast."""
import math
import json
from collections import defaultdict
from ops.wave24_temporal_split import split
from ops.wave24_metrics import evaluate

def fit(rows):
    leagues=defaultdict(lambda:[0,0,0])
    teams=defaultdict(lambda:[0,0,0])
    for _,league,h,a,hg,ag in rows:
        l=leagues[league]
        l[0]+=1; l[1]+=hg; l[2]+=ag
        for t,g,c in ((h,hg,ag),(a,ag,hg)):
            v=teams[league,t]
            v[0]+=1; v[1]+=g; v[2]+=c
    return dict(leagues),dict(teams)

def predict(model,league,h,a):
    leagues,teams=model
    n,hg,ag=leagues[league]
    home=(hg+1)/(n+1)
    away=(ag+1)/(n+1)
    avg=(home+away)/2
    def strengths(t):
        n,g,c=teams.get((league,t),(0,0,0))
        return (g+10*avg)/((n+10)*avg),(c+10*avg)/((n+10)*avg)
    ha,hd=strengths(h); aa,ad=strengths(a)
    def pmf(lam):
        lam=min(12,max(.01,lam))
        p=[math.exp(-lam)]
        for k in range(1,61):
            p.append(p[-1]*lam/k)
        return p
    p=[0.,0.,0.]
    for i,x in enumerate(pmf(home*ha*ad)):
        for j,y in enumerate(pmf(away*aa*hd)):
            p[0 if i>j else 1 if i==j else 2]+=x*y
    s=sum(p)
    return tuple(x/s for x in p)

def run(root):
    g=split(root)
    model=fit(g["train"])
    result={}
    for key in ("validation","test"):
        rows=g[key]
        labels=[0 if hg>ag else 1 if hg==ag else 2 for _,_,_,_,hg,ag in rows]
        result[key]={"poisson":evaluate((predict(model,l,h,a),y) for (_,l,h,a,_,_),y in zip(rows,labels)),
                     "uniform":evaluate(((1/3,)*3,y) for y in labels)}
    return {"scores":result,"counts":{k:len(v) for k,v in g.items()},"research_only":True,"availability_verified":False,"production_gate":"HOLD"}
if __name__=="__main__":
    print(json.dumps(run("research/wave24_history"),allow_nan=False,indent=2))
