"""Offline date-based features; seven-day assumed availability lag."""
from collections import defaultdict,deque
from datetime import date,timedelta
from itertools import groupby

def build(rows):
    history=defaultdict(lambda:deque(maxlen=10))
    pending=deque()
    out=[]
    def features(key):
        h=history[key]; n=len(h)
        return [n,sum(x[0] for x in h)/max(n,1),sum(x[1] for x in h)/max(n,1),sum(x[2] for x in h)/max(n,1)]
    for day,batch in groupby(sorted(rows),key=lambda r:r[0]):
        now=date.fromisoformat(day)
        while pending and pending[0][0]<=now:
            _,key,value=pending.popleft()
            history[key].append(value)
        for _,l,h,a,hg,ag in batch:
            x=features((l,h))+features((l,a))
            y=0 if hg>ag else 1 if hg==ag else 2
            out.append((day,x,y))
            pending.append((now+timedelta(days=7),(l,h),(hg,ag,3 if y==0 else 1 if y==1 else 0)))
            pending.append((now+timedelta(days=7),(l,a),(ag,hg,3 if y==2 else 1 if y==1 else 0)))
    return out
