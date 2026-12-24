"""Offline handicap outcome calibration, not betting ROI."""
import math,json
from ops.wave24_temporal_split import split
from ops.wave25_decay_training import fit
from ops.wave24_metrics import evaluate

def distribution(model,l,h,a):
    leagues,teams=model
    n,hg,ag=leagues[l]
    home=(hg+1)/(n+1); away=(ag+1)/(n+1); avg=(home+away)/2
    def strengths(t):
        n,g,c=teams.get((l,t),(0,0,0))
        return (g+10*avg)/((n+10)*avg),(c+10*avg)/((n+10)*avg)
    ha,hd=strengths(h); aa,ad=strengths(a)
    def pmf(v):
        v=min(12,max(.01,v)); p=[math.exp(-v)]
        for k in range(1,61): p.append(p[-1]*v/k)
        return p
    d=[0.]*121
    for i,x in enumerate(pmf(home*ha*ad)):
        for j,y in enumerate(pmf(away*aa*hd)): d[i-j+60]+=x*y
    s=sum(d)
    return [v/s for v in d]

def settlement(diff,q):
    if type(diff) is not int or type(q) is not int: raise ValueError("integer goals and quarter ticks required")
    legs=(q,q) if q%2==0 else (q-1,q+1)
    return sum((4*diff+k>0)-(4*diff+k<0) for k in legs)

def run():
    g=split("research/wave24_history")
    model=fit(g["train"],365)
    rows=[(distribution(model,l,h,a),hg-ag) for _,l,h,a,hg,ag in g["validation"]]
    result={}
    for q in range(-12,13):
        b=0.; observed=[0]*5; predicted=[0.]*5
        for d,y in rows:
            p=[0.]*5
            for i,v in enumerate(d): p[settlement(i-60,q)+2]+=v
            k=settlement(y,q)+2
            observed[k]+=1
            for i,v in enumerate(p):
                predicted[i]+=v
                b+=(v-(i==k))**2
        n=len(rows)
        result[str(q/4)]={"n":n,"brier":b/n,"observed":observed,"predicted":[v/n for v in predicted]}
    assert settlement(3,-11)==1 and settlement(3,-12)==0 and settlement(2,-11)==-2
    return {"lines":result,"train_n":len(g["train"]),"reserved_holdout_used":False,"odds_verified":False,"production_gate":"HOLD","research_only":True}
if __name__=="__main__": print(json.dumps(run(),allow_nan=False))
