"""Two-stage Dixon-Coles correction; not joint maximum likelihood."""
import math
import json
from ops.wave24_poisson_baseline import fit
from ops.wave24_temporal_split import split
from ops.wave24_metrics import evaluate

def rates(model,l,h,a):
    leagues,teams=model
    n,hg,ag=leagues[l]
    home,away=(hg+1)/(n+1),(ag+1)/(n+1)
    avg=(home+away)/2
    def strength(t):
        n,g,c=teams.get((l,t),(0,0,0))
        return (g+10*avg)/((n+10)*avg),(c+10*avg)/((n+10)*avg)
    ha,hd=strength(h); aa,ad=strength(a)
    return min(12,max(.01,home*ha*ad)),min(12,max(.01,away*aa*hd))

def tau(i,j,x,y,r):
    return {(0,0):1-x*y*r,(0,1):1+x*r,(1,0):1+y*r,(1,1):1-r}.get((i,j),1.)

def estimate(rows,model):
    data=[(*rates(model,l,h,a),hg,ag) for _,l,h,a,hg,ag in rows]
    candidates=[]
    for k in range(-20,21):
        r=k/100
        if any(min(tau(i,j,x,y,r) for i,j in ((0,0),(0,1),(1,0),(1,1)))<=0 for x,y,_,_ in data):
            continue
        candidates.append((sum(math.log(tau(i,j,x,y,r)) for x,y,i,j in data),r))
    return max(candidates,key=lambda v:(v[0],-abs(v[1])))[1]

def predict(model,l,h,a,r):
    x,y=rates(model,l,h,a)
    if min(tau(i,j,x,y,r) for i,j in ((0,0),(0,1),(1,0),(1,1)))<=0:
        r=0.
    def pmf(v):
        p=[math.exp(-v)]
        for k in range(1,61): p.append(p[-1]*v/k)
        return p
    p=[0.,0.,0.]
    for i,u in enumerate(pmf(x)):
        for j,v in enumerate(pmf(y)):
            p[0 if i>j else 1 if i==j else 2]+=u*v*tau(i,j,x,y,r)
    return tuple(v/sum(p) for v in p)

def run(root):
    g=split(root); model=fit(g["train"]); rho=estimate(g["train"],model)
    scores={}
    for key in ("validation","test"):
        scores[key]={name:evaluate((predict(model,l,h,a,r),0 if hg>ag else 1 if hg==ag else 2) for _,l,h,a,hg,ag in g[key]) for name,r in (("poisson",0.),("dc",rho))}
    return {"rho":rho,"scores":scores,"research_only":True,"production_gate":"HOLD","availability_verified":False}
if __name__=="__main__":
    print(json.dumps(run("research/wave24_history"),allow_nan=False,indent=2))
