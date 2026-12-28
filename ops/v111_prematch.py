"""StatsBomb Open Data https://github.com/statsbomb/open-data
Historical pre-match ablation. Research only.
"""
import csv,datetime,hashlib,io,json,math,time,urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss,brier_score_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

hashes={}
def get(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url,timeout=25) as f:
                raw=f.read()
            hashes[url]=hashlib.sha256(raw).hexdigest()
            return raw
        except OSError:
            if attempt==2: raise
            time.sleep(2**attempt)

def sb(path):
    return json.loads(get('https://raw.githubusercontent.com/statsbomb/open-data/master/data/'+path+'.json'))

from collections import defaultdict
from itertools import groupby
def extract(m):
    h=m['home_team']['home_team_id']
    a=m['away_team']['away_team_id']
    x={h:0.,a:0.}
    shots=0
    for e in sb('events/'+str(m['match_id'])):
        if e['type']['name']=='Shot' and e['period']<=2:
            p=float(e['shot']['statsbomb_xg'])
            assert 0<=p<=1
            x[e['team']['id']]+=p
            shots+=1
    assert shots>0
    return (m['match_date'],h,a,m['home_score'],m['away_score'],x[h],x[a],shots)

ids=[2,9,11,12,7]
catalog=sb('competitions')
samples=[]
coverage={}
for cid in ids:
    entry=next((c for c in catalog if c['competition_id']==cid and c['season_name']=='2015/2016'),None)
    if not entry:
        coverage[cid]=0
        print('COVER missing',cid)
        continue
    matches=sb(f"matches/{cid}/{entry['season_id']}")
    n=306 if cid==9 else 380
    coverage[cid]=len(matches)
    if len(matches)!=n or len({m['match_id'] for m in matches})!=n:
        print('COVER excluded',cid,len(matches))
        continue
    with ThreadPoolExecutor(max_workers=6) as pool:
        rows=sorted(pool.map(extract,matches))
    assert len({(r[1],r[2]) for r in rows})==n
    history=defaultdict(list)
    elo=defaultdict(lambda:1500.)
    for day,group in groupby(rows,lambda r:r[0]):
        updates=[]
        for _,h,a,g,k,u,v,_ in group:
            gap=elo[h]-elo[a]
            if min(len(history[h]),len(history[a]))>=5:
                base=[gap,abs(gap)]+[int(cid==i) for i in ids]
                extra=[]
                for team in (h,a):
                    assert history[team][-1][0]<day
                    for length in (5,10):
                        z=np.mean([r[1:] for r in history[team][-length:]],axis=0)
                        base.extend(z[:2])
                        extra.extend(z[2:])
                samples.append((day,cid,base,base+extra,0 if g>k else 1 if g==k else 2,int(g+k>=3)))
            delta=20*((1 if g>k else .5 if g==k else 0)-1/(1+10**((-gap-60)/400)))
            updates.append((h,a,g,k,u,v,delta))
        for h,a,g,k,u,v,delta in updates:
            history[h].append((day,g,k,u,v))
            history[a].append((day,k,g,v,u))
            elo[h]+=delta
            elo[a]-=delta
    print('COVER',cid,len(rows),sum(r[-1] for r in rows),flush=True)

dates=np.array([r[0] for r in samples])
tr=dates<'2016-03-01'
te=~tr
assert dates[tr].max()<dates[te].min()
out=dict(source='StatsBomb Open Data 2015/16',gate='HOLD',training=int(tr.sum()),testing=int(te.sum()),cutoff='2016-03-01')
weights={}
for task,col in [('1X2',4),('over25',5)]:
    y=np.array([r[col] for r in samples])
    t=y[te]
    scores={}
    losses=[]
    for name,i in [('form',2),('form_xg',3)]:
        X=np.array([r[i] for r in samples])
        model=make_pipeline(StandardScaler(),LogisticRegression(C=.1,max_iter=1000)).fit(X[tr],y[tr])
        p=model.predict_proba(X[te])
        assert np.allclose(p.sum(1),1)
        loss=-np.log(p[np.arange(len(t)),t])
        losses.append(loss)
        bs=np.mean((p[:,1]-t)**2) if col==5 else np.mean(np.sum((p-np.eye(3)[t])**2,axis=1))
        scores[name]=[float(loss.mean()),float(bs),float(np.mean(p.argmax(1)==t))]
        sc,reg=model.steps[0][1],model.steps[1][1]
        weights[task+name]=[v.tolist() for v in (sc.mean_,sc.scale_,reg.coef_,reg.intercept_,reg.classes_)]
    idx=np.unique(dates[te],return_inverse=True)[1]
    d=np.bincount(idx,weights=losses[1]-losses[0])
    draws=np.random.default_rng(111).integers(len(d),size=(3000,len(d)))
    scores['LL_delta_CI']=np.quantile(d[draws].sum(1)/np.bincount(idx)[draws].sum(1),[.025,.975]).tolist()
    out[task]=scores
print('SCORES',json.dumps(out))
out.update(coverage=coverage,hashes=hashes,weights=weights,metrics=['logloss','brier','accuracy'])
json.dump(out,open('out/prematch.json','w'),indent=2)
