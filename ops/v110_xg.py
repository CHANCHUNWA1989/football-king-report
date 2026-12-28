"""StatsBomb Open Data https://github.com/statsbomb/open-data
Historical shot conversion only. No raw event publication or pre-match use.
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

fresh={}
for league in ['E0','SP1','D1','I1','F1']:
    try:
        raw=get('https://www.football-data.co.uk/mmz4281/2627/'+league+'.csv')
        rows=list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
        dates=[]
        seen=set()
        for r in rows:
            if r.get('FTR') not in ('H','D','A'): continue
            d=datetime.datetime.strptime(r['Date'],'%d/%m/%Y').date().isoformat()
            if not '2026-07-01'<=d<='2026-12-28': continue
            a,b=int(r['FTHG']),int(r['FTAG'])
            key=r['HomeTeam'],r['AwayTeam']
            assert r['Div']==league and key not in seen and min(a,b)>=0 and r['FTR']==('H' if a>b else 'A' if a<b else 'D')
            seen.add(key)
            dates.append(d)
        fresh[league]=[len(dates),max(dates)]
    except Exception as e: fresh[league]=type(e).__name__
print('COVER',fresh,flush=True)

def sb(path):
    return json.loads(get('https://raw.githubusercontent.com/statsbomb/open-data/master/data/'+path+'.json'))
def extract(match):
    day,mid=match
    rows=[]
    ids=set()
    for e in sb('events/'+str(mid)):
        if e['type']['name']!='Shot' or e['period']>4: continue
        s=e['shot']
        if s['type']['name']=='Penalty': continue
        assert e['id'] not in ids and e.get('match_id',mid)==mid
        ids.add(e['id'])
        x,y=e['location'][:2]
        dx,dy=120-x,abs(y-40)
        assert 0<=dx<=120 and dy<=40
        dist=math.hypot(dx,dy)
        angle=math.atan2(8*dx,dist**2-16)
        features=[dist,angle,dy,int(s['body_part']['name']=='Head'),int(s['type']['name']=='Free Kick'),int(s.get('first_time',False)),int(e.get('under_pressure',False)),int(s.get('one_on_one',False))]
        rows.append((day,mid,features,int(s['outcome']['name']=='Goal'),float(s['statsbomb_xg'])))
    return rows

matches=[]
for cid,sid,n in [(43,3,64),(55,43,51),(43,106,64)]:
    batch=sb(f'matches/{cid}/{sid}')
    assert len(batch)==n
    matches.extend((m['match_date'],m['match_id']) for m in batch)
assert len(set(i for _,i in matches))==179
with ThreadPoolExecutor(max_workers=5) as pool:
    rows=[r for group in pool.map(extract,sorted(matches)) for r in group]
X=np.array([r[2] for r in rows])
Y=np.array([r[3] for r in rows])
P=np.array([r[4] for r in rows])
split=np.array([int(r[0][:4]) for r in rows])
assert set(split)=={2018,2021,2022} and np.all((P>=0)&(P<=1))
train=split<2022
test=~train
assert max(r[0] for r in rows if r[0]<'2022')<min(r[0] for r in rows if r[0]>='2022')
def score(p):
    return [round(float(v),6) for v in (log_loss(Y[test],p),brier_score_loss(Y[test],p),sum(p))]
scores={'constant':score(np.full(test.sum(),Y[train].mean())),'StatsBomb':score(P[test])}
models={}
for name,n in [('geometry',3),('context',8)]:
    model=make_pipeline(StandardScaler(),LogisticRegression(max_iter=500)).fit(X[train,:n],Y[train])
    p=model.predict_proba(X[test,:n])[:,1]
    scores[name]=score(p)
    scaler,reg=model.steps[0][1],model.steps[1][1]
    w=reg.coef_[0]/scaler.scale_
    b=float(reg.intercept_[0]-w@scaler.mean_)
    np.testing.assert_allclose(p,1/(1+np.exp(-X[test,:n]@w-b)))
    models[name]=dict(weights=w.tolist(),intercept=b)
report=dict(source='StatsBomb Open Data',gate='HOLD',training=int(train.sum()),testing=int(test.sum()),goals=int(Y[test].sum()),metrics=['logloss','brier','sum_xg'],scores=scores)
print('SCORES',json.dumps(report))
report.update(models=models,fields=['distance','angle_rad','lateral','header','free_kick','first_time','pressure','one_on_one'],coverage=fresh,hashes=hashes)
json.dump(report,open('out/xg.json','w'),indent=2)
