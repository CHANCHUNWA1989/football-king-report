"""Research only. Predict before updating each match day."""
import csv, io, json, hashlib, itertools, urllib.request, datetime
from collections import defaultdict
import numpy as np
from lightgbm import LGBMClassifier
from catboost import CatBoostClassifier

leagues=['E0','SP1','D1','I1','F1']
data=[]
sources={}
states={}
for league in leagues:
    rating=defaultdict(lambda:1500.)
    form=defaultdict(list)
    for season in ['2122','2223','2324','2425','2526']:
        url=f'https://www.football-data.co.uk/mmz4281/{season}/{league}.csv'
        with urllib.request.urlopen(url,timeout=30) as f:
            raw=f.read(4000001)
        assert len(raw)<4000001
        sources[url]=hashlib.sha256(raw).hexdigest()
        rows=[]
        for r in csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))):
            if not any(r.values()): continue
            d=datetime.datetime.strptime(r['Date'],'%d/%m/%Y').date()
            assert r['Div']==league and 7<=((d.year-2000-int(season[:2]))*12+d.month)<=18
            h,a=r['HomeTeam'],r['AwayTeam']
            g,k=int(r['FTHG']),int(r['FTAG'])
            assert h and a and h!=a and min(g,k)>=0
            try:
                odds=np.array([float(r['Avg'+s]) for s in 'HDA'])
                assert np.isfinite(odds).all() and min(odds)>1
                market=(1/odds)/sum(1/odds)
            except (KeyError,ValueError,TypeError,AssertionError):
                market=None
            rows.append((d,h,a,g,k,market))
        size=18 if league=='D1' or (league=='F1' and season>='2324') else 20
        teams={r[1] for r in rows}
        assert len(teams)==size and len(rows)==size*(size-1)
        assert {(r[1],r[2]) for r in rows}==set(itertools.permutations(teams,2))
        for day,group in itertools.groupby(sorted(rows,key=lambda x:x[0]),lambda x:x[0]):
            updates=[]
            for _,h,a,g,k,m in group:
                gap=rating[h]-rating[a]
                e=1/(1+10**((-gap-60)/400))
                draw=1.12*e*(1-e)
                elo=[e*(1-draw),draw,(1-e)*(1-draw)]
                x=[gap,abs(gap),rating[h],rating[a],*[int(league==l) for l in leagues]]
                for team in (h,a):
                    for n in (5,10):
                        recent=form[team][-n:]
                        x.extend([len(recent),*[(sum(v[i] for v in recent)+2.7)/(len(recent)+2) for i in range(2)]])
                y=0 if g>k else 1 if g==k else 2
                data.append((season,league,x,y,elo,m))
                updates.append((h,a,g,k,20*(1-y/2-e)))
            for h,a,g,k,delta in updates:
                rating[h]+=delta
                rating[a]-=delta
                form[h].append((g,k))
                form[a].append((k,g))
    states[league]={t:[rating[t],form[t][-10:]] for t in rating}

def score(p,y):
    assert np.isfinite(p).all() and np.allclose(p.sum(1),1) and p.min()>0
    return [float(-np.log(p[np.arange(len(y)),y]).mean()),float(((p-np.eye(3)[y])**2).sum(1).mean()),float((p.argmax(1)==y).mean())]

results={}
for season in ['2324','2425','2526']:
    train=[r for r in data if r[0]<season]
    test=[r for r in data if r[0]==season]
    X,Y=[r[2] for r in train],[r[3] for r in train]
    x=np.array([r[2] for r in test])
    y=np.array([r[3] for r in test])
    l=LGBMClassifier(n_estimators=80,num_leaves=7,learning_rate=.04,min_child_samples=80,random_state=42,n_jobs=2,verbosity=-1).fit(np.array(X),Y)
    c=CatBoostClassifier(iterations=100,depth=4,learning_rate=.05,random_seed=42,thread_count=2,verbose=False,allow_writing_files=False).fit(X,Y)
    p=dict(elo=np.array([r[4] for r in test]),light=l.predict_proba(x),cat=c.predict_proba(x))
    p['blend']=.5*p['elo']+.25*p['light']+.25*p['cat']
    mask=np.array([r[5] is not None for r in test])
    paired={k:score(v[mask],y[mask]) for k,v in p.items()} if mask.any() else {}
    if paired: paired['market']=score(np.array([r[5] for r in test if r[5] is not None]),y[mask])
    results[season]=dict(train=len(train),test=len(test),matched=int(mask.sum()),all={k:score(v,y) for k,v in p.items()},paired=paired)
    print('SCORES',season,json.dumps(results[season]))
    if season=='2526':
        l.booster_.save_model('out/light.txt')
        c.save_model('out/cat.cbm')
json.dump(dict(gate='HOLD',metrics=['logloss','brier','accuracy'],results=results,sources=sources,final_state=states,weights=[.5,.25,.25]),open('out/report.json','w'),indent=2)
