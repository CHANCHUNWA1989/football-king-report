"""Offline totals research; no odds or reserved holdout."""
import math,json
from ops.wave24_temporal_split import split
from ops.wave25_decay_training import fit
from ops.wave36_handicap import settlement

def distribution(model,l,h,a):
    leagues,teams=model
    n,hg,ag=leagues[l]
    home=(hg+1)/(n+1); away=(ag+1)/(n+1); avg=(home+away)/2
    def strengths(t):
        n,g,c=teams.get((l,t),(0,0,0))
        return (g+10*avg)/((n+10)*avg),(c+10*avg)/((n+10)*avg)
    ha,hd=strengths(h); aa,ad=strengths(a)
    lam=min(12,max(.01,home*ha*ad))+min(12,max(.01,away*aa*hd))
    p=[math.exp(-lam)]
    for k in range(1,121): p.append(p[-1]*lam/k)
    return [v/sum(p) for v in p]

def run():
    g=split("research/wave24_history")
    model=fit(g["train"],365)
    rows=[(distribution(model,l,h,a),hg+ag) for _,l,h,a,hg,ag in g["validation"]]
    result={}
    for q in range(4,25):
        b=0.; observed=[0]*5; predicted=[0.]*5
        for d,y in rows:
            p=[0.]*5
            for i,v in enumerate(d): p[settlement(i,-q)+2]+=v
            k=settlement(y,-q)+2
            observed[k]+=1
            for i,v in enumerate(p):
                predicted[i]+=v
                b+=(v-(i==k))**2
        n=len(rows)
        result[str(q/4)]={"n":n,"brier":b/n,"observed":observed,"predicted":[v/n for v in predicted]}
    assert settlement(3,-11)==1 and settlement(2,-9)==-1 and settlement(3,-12)==0
    return {"over_lines":result,"train_n":len(g["train"]),"reserved_holdout_used":False,"odds_verified":False,"production_gate":"HOLD","research_only":True}
if __name__=="__main__": print(json.dumps(run(),allow_nan=False))
