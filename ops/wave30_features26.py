from collections import defaultdict,deque
from datetime import date,timedelta
from itertools import groupby

def build(rows, freeze_date=None):
    hist=defaultdict(lambda:deque(maxlen=10))
    rating=defaultdict(lambda:1500.)
    pending=deque()
    out=[]
    def form(key):
        h=hist[key]; n=len(h)
        return [n]+[sum(v[i] for v in h)/max(n,1) for i in range(3)]
    for day,batch in groupby(sorted(rows),key=lambda r:r[0]):
        now=date.fromisoformat(day)
        while pending and pending[0][0]<=now:
            _,hk,ak,hg,ag,delta=pending.popleft()
            hp=3 if hg>ag else 1 if hg==ag else 0
            ap=3 if ag>hg else 1 if hg==ag else 0
            for key,v in ((hk,(hg,ag,hp)),(ak,(ag,hg,ap)),(hk+("home",),(hg,ag,hp)),(ak+("away",),(ag,hg,ap))):
                hist[key].append(v)
            rating[hk]+=delta
            rating[ak]-=delta
        for _,l,h,a,hg,ag in batch:
            hk,ak=(l,h),(l,a)
            diff=rating[hk]-rating[ak]+60
            x=form(hk)+form(ak)+form(hk+("home",))+form(ak+("away",))+[rating[hk],rating[ak],diff]
            y=0 if hg>ag else 1 if hg==ag else 2
            expected=1/(1+10**(-diff/400))
            delta=20*((1 if y==0 else .5 if y==1 else 0)-expected)
            if freeze_date is None or day < freeze_date:
                pending.append((now+timedelta(days=7),hk,ak,hg,ag,delta))
            out.append((day,x,y))
    return out
