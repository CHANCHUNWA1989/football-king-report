"""Research scoring for ordered home/draw/away probabilities."""
import math

def evaluate(records):
    losses, briers, rps = [], [], []
    bins = [[0, 0.0, 0] for _ in range(10)]
    for p, outcome in records:
        if type(outcome) is not int or outcome not in (0,1,2):
            raise ValueError("invalid outcome")
        if len(p) != 3 or any(type(x) not in (float,int) or not math.isfinite(x) or not 0 <= x <= 1 for x in p) or abs(sum(p)-1)>1e-9:
            raise ValueError("invalid probabilities")
        y = [int(i == outcome) for i in range(3)]
        losses.append(-math.log(max(p[outcome], 1e-15)))
        briers.append(sum((a-b)**2 for a,b in zip(p,y)))
        rps.append(sum((sum(p[:i])-sum(y[:i]))**2 for i in (1,2))/2)
        for a,b in zip(p,y):
            bucket = bins[min(9,int(a*10))]
            bucket[0] += 1
            bucket[1] += a
            bucket[2] += b
    n = len(losses)
    if not n:
        raise ValueError("empty evaluation")
    return {"n":n,"log_loss":math.fsum(losses)/n,
            "brier":math.fsum(briers)/n,"rps":math.fsum(rps)/n,
            "pooled_ece":sum(abs(s-o) for c,s,o in bins)/(3*n),
            "research_only":True,"production_gate":"HOLD"}
