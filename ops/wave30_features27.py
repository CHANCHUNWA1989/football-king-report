from collections import defaultdict,deque
from datetime import date,timedelta
from itertools import groupby
from ops.wave30_features26 import build as base

def build(rows, freeze_date=None):
    rows=sorted(rows)
    old=base(rows,freeze_date)
    hist=defaultdict(lambda:deque(maxlen=60))
    league=defaultdict(lambda:deque(maxlen=500))
    ratings=defaultdict(lambda:1500.)
    pending=deque()
    out=[]
    def weighted(h,now,half):
        w=[2**(-(now-d).days/half) for d,*_ in h]
        return [sum(a*r[i+1] for a,r in zip(w,h))/max(sum(w),1e-12) for i in range(3)]
    for day,batch in groupby(zip(rows,old),key=lambda z:z[0][0]):
        now=date.fromisoformat(day)
        while pending and pending[0][0]<=now:
            _,d,l,h,a,hg,ag,delta,hr,ar=pending.popleft()
            hist[l,h].append((d,hg,ag,(ar-1500)/400))
            hist[l,a].append((d,ag,hg,(hr-1500)/400))
            league[l].append((d,hg,ag,1 if hg==ag else 0))
            ratings[l,h]+=delta
            ratings[l,a]-=delta
        for (_,l,h,a,hg,ag),(_,x,y) in batch:
            hr,ar=ratings[l,h],ratings[l,a]
            extra=[]
            for half in (90,365):
                extra+=weighted(hist[l,h],now,half)+weighted(hist[l,a],now,half)
            extra+=weighted(league[l],now,365)
            expected=1/(1+10**(-(hr-ar+60)/400))
            if freeze_date is None or day < freeze_date:
                pending.append((now+timedelta(days=7),now,l,h,a,hg,ag,20*((1 if y==0 else .5 if y==1 else 0)-expected),hr,ar))
            out.append((day,x+extra,y))
    return out
