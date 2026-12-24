"""Research-only paired uncertainty estimates; no archive access."""
import math,random
from collections import defaultdict
def compare(records, repeats=2000, seed=42):
    blocks=defaultdict(list)
    for day,y,p,q in records:
        if y not in (0,1,2): raise ValueError("outcome")
        for v in (p,q):
            if len(v)!=3 or any(not math.isfinite(x) or x<0 or x>1 for x in v) or abs(sum(v)-1)>1e-8: raise ValueError("probabilities")
        blocks[day].append(math.log(max(q[y],1e-15))-math.log(max(p[y],1e-15)))
    b=[(sum(v),len(v)) for _,v in sorted(blocks.items())]
    if len(b)<2 or repeats<100: raise ValueError("insufficient blocks or repeats")
    rng=random.Random(seed)
    draws=[]
    for _ in range(repeats):
        sample=rng.choices(b,k=len(b))
        draws.append(sum(x for x,n in sample)/sum(n for x,n in sample))
    draws.sort()
    lo,hi=draws[int(.025*(repeats-1))],draws[int(.975*(repeats-1))]
    return {"difference":sum(x for x,n in b)/sum(n for x,n in b),"ci95":[lo,hi],"blocks":len(b),"repeats":repeats,"seed":seed,"lower_loss_supported":hi<0,"research_only":True,"production_gate":"HOLD"}
