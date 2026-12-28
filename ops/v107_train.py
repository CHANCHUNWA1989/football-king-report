"""Research only. Predict before updating each match day."""
import csv, io, json, hashlib, itertools, urllib.request, datetime
from collections import defaultdict
import numpy as np
from lightgbm import LGBMClassifier
from catboost import CatBoostClassifier

leagues=['E0','SP1','D1','I1','F1']
data=[]
games=[]
sources={}
states={}
for league in leagues:
    rating=defaultdict(lambda:1500.)
    form=defaultdict(list)
    for season in ['2021','2122','2223','2324','2425','2526','2627']:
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
            if season=='2627' and (d>datetime.date(2026,12,27) or not r.get('FTR')): continue
            h,a=r['HomeTeam'],r['AwayTeam']
            g,k=int(r['FTHG']),int(r['FTAG'])
            assert h and a and h!=a and min(g,k)>=0
            try:
                odds=np.array([float(r['Avg'+s]) for s in 'HDA'])
                assert np.isfinite(odds).all() and min(odds)>1
                market=(1/odds)/sum(1/odds)
            except (KeyError,ValueError,TypeError,AssertionError):
                market=None
            assert r['FTR']==('H' if g>k else 'D' if g==k else 'A')
            try:
                o=np.array([float(r['Avg'+sign+'2.5']) for sign in '><'])
                if not np.isfinite(o).all() or min(o)<=1: raise ValueError()
                ou=o.tolist()
            except (ValueError,TypeError,KeyError):
                ou=None
            rows.append((d,h,a,g,k,market,ou))
        size=18 if league=='D1' or (league=='F1' and season>='2324') else 20
        teams={r[1] for r in rows}
        if season=='2627':
            assert len(rows)>0 and len({(r[1],r[2]) for r in rows})==len(rows)
            print('COVER',league,len(rows),max(r[0] for r in rows))
        else:
            assert len(teams)==size and len(rows)==size*(size-1)
            assert {(r[1],r[2]) for r in rows}==set(itertools.permutations(teams,2))
        for day,group in itertools.groupby(sorted(rows,key=lambda x:x[0]),lambda x:x[0]):
            updates=[]
            for _,h,a,g,k,m,ou in group:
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
                games.append((season,league,h,a,g,k))
                data.append((season,league,x,y,elo,m,int(g+k>=3),ou,str(day),h,a))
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

from scipy.optimize import minimize
from scipy.special import softmax
from scipy.stats import skellam

def dc(league,season):
    past=[r for r in games if r[1]==league and r[0]<season]
    future=[r for r in games if r[1]==league and r[0]==season]
    teams=sorted({t for r in past+future for t in r[2:4]})
    n=len(teams)
    def rates(b,rows):
        h,a=[np.array([teams.index(r[i]) for r in rows]) for i in [2,3]]
        return np.exp(b[-3]+b[h]+b[n+a]),np.exp(b[-2]+b[a]+b[n+h])
    g,k=[np.array([r[i] for r in past]) for i in [4,5]]
    w=np.array([.7**(int(season[:2])-int(r[0][:2])-1) for r in past])
    def loss(b):
        u,v=rates_cached(b)
        rho=b[-1]
        tau=np.select([(g==0)&(k==0),(g==0)&(k==1),(g==1)&(k==0),(g==1)&(k==1)],
                      [1-u*v*rho,1+u*rho,1+v*rho,1-rho],default=1.)
        return w@(u+v-g*np.log(u)-k*np.log(v)-np.log(tau))+6*(b[:-3]@b[:-3])
    H,A=[np.array([teams.index(r[i]) for r in past]) for i in [2,3]]
    def rates_cached(b):
        return np.exp(b[-3]+b[H]+b[n+A]),np.exp(b[-2]+b[A]+b[n+H])
    fit=minimize(loss,np.zeros(2*n+3),method='L-BFGS-B',bounds=[(-.65,.65)]*(2*n)+[(-.5,.7)]*2+[(-.12,0)])
    if not fit.success: raise RuntimeError(fit.message)
    b=fit.x
    params[league]=dict(teams=teams,b=b.tolist())
    u,v=rates(b,future)
    totals.extend(1-np.exp(-u-v)*(1+u+v+(u+v)**2/2))
    delta=b[-1]*u*v*np.exp(-u-v)
    return np.column_stack([skellam.sf(0,u,v)+delta,skellam.pmf(0,u,v)-2*delta,skellam.cdf(-1,u,v)+delta])

def mix(z,b):
    return softmax(np.log(z@b[:4])/b[4],axis=1)

archive=[]
results={}
params={}
for season in ['2122','2223','2324','2425','2526','2627']:
    train=[r for r in data if r[0]<season]
    test=[r for r in data if r[0]==season]
    X,Y=[r[2] for r in train],[r[3] for r in train]
    x=np.array([r[2] for r in test])
    y=np.array([r[3] for r in test])
    l=LGBMClassifier(n_estimators=80,num_leaves=7,learning_rate=.04,min_child_samples=80,random_state=42,n_jobs=2,verbosity=-1).fit(np.array(X),Y)
    c=CatBoostClassifier(iterations=100,depth=4,learning_rate=.05,random_seed=42,thread_count=2,verbose=False,allow_writing_files=False).fit(X,Y)
    p=dict(elo=np.array([r[4] for r in test]),light=l.predict_proba(x),cat=c.predict_proba(x))
    p['blend']=.5*p['elo']+.25*p['light']+.25*p['cat']
    totals=[]
    p['dc']=np.vstack([dc(lg,season) for lg in leagues])
    z=np.stack([p[key] for key in ['elo','light','cat','dc']],axis=-1)
    if season<'2324':
        archive.append((z,y))
        continue
    Z,T=map(np.concatenate,zip(*archive))
    def objective(b):
        return -np.log(mix(Z,b)[np.arange(len(T)),T]).mean()+.002*np.sum((b[:4]-.25)**2)
    opt=minimize(objective,[.25]*4+[1.],method='SLSQP',bounds=[(0,1)]*4+[(.75,1.5)],constraints={'type':'eq','fun':lambda b:b[:4].sum()-1},tol=1e-9)
    assert opt.success
    p['adaptive']=mix(z,opt.x)
    archive.append((z,y))
    np.savez_compressed('out/'+season+'.npz',y=y,z=z,adaptive=p['adaptive'])
    mask=np.array([r[5] is not None for r in test])
    paired={k:score(v[mask],y[mask]) for k,v in p.items()} if mask.any() else {}
    if paired: paired['market']=score(np.array([r[5] for r in test if r[5] is not None]),y[mask])
    results[season]=dict(train=len(train),test=len(test),matched=int(mask.sum()),all={k:score(v,y) for k,v in p.items()},paired=paired)
    results[season]['fit']=opt.x.tolist()
    if season=='2627':
        print('SCORES 1X2',len(train),len(test),int(mask.sum()),paired)
        print('SCORES ALL',results[season]['all']['adaptive'])
    if season=='2627':
        l.booster_.save_model('out/light.txt')
        c.save_model('out/cat.cbm')
json.dump(dict(gate='HOLD',metrics=['logloss','brier','accuracy'],results=results,sources=sources,final_state=states,dc=params,order=['elo','light','cat','dc','temperature']),open('out/report.json','w'),indent=2)

prior=[]
summary={}
for season in ['2324','2425','2526','2627']:
    train=[r for r in data if r[0]<season]
    test=[r for r in data if r[0]==season]
    X,Y=[r[2] for r in train],[r[6] for r in train]
    x=np.array([r[2] for r in test])
    y=np.array([r[6] for r in test])
    l=LGBMClassifier(n_estimators=80,num_leaves=7,learning_rate=.04,min_child_samples=80,random_state=42,n_jobs=2,verbosity=-1).fit(np.array(X),Y)
    c=CatBoostClassifier(iterations=100,depth=4,learning_rate=.05,random_seed=42,thread_count=2,verbose=False,allow_writing_files=False).fit(X,Y)

    totals=[]
    for lg in leagues: dc(lg,season)
    q=np.column_stack([totals,l.predict_proba(x)[:,1],c.predict_proba(x)[:,1]])
    if season!='2627':
        prior.append((q,y))
        continue
    Q,t=map(np.concatenate,zip(*prior))
    def predict(q,b):
        v=q@b[:3]
        return 1/(1+np.exp(-np.log(v/(1-v))/b[3]))
    def cost(b):
        v=predict(Q,b)
        return -np.mean(np.log(np.where(t,v,1-v)))+.002*np.sum((b[:3]-1/3)**2)
    fit=minimize(cost,[1/3]*3+[1.],method='SLSQP',bounds=[(0,1)]*3+[(.75,1.5)],constraints={'type':'eq','fun':lambda b:b[:3].sum()-1},tol=1e-9)
    assert fit.success
    v=predict(q,fit.x)
    def metrics(p,t):
        assert np.isfinite(p).all() and np.all((p>0)&(p<1))
        return [float(-np.log(np.where(t,p,1-p)).mean()),float(np.mean((p-t)**2)),float(np.mean((p>=.5)==t))]
    idx=[i for i,r in enumerate(test) if r[7] is not None]
    summary=dict(weights_temperature=fit.x.tolist(),all=metrics(v,y),matched=len(idx),executable_ev=None,reason='missing quote timestamps',gate='HOLD')
    if idx:
        odds=np.array([test[i][7] for i in idx])
        market=odds[:,1]/odds.sum(1)
        summary.update(model=metrics(v[idx],y[idx]),market=metrics(market,y[idx]))
        side=(v[idx]<.5).astype(int)
        # Compare both sides and select at most one per fixture.
        ev=odds*np.column_stack([v[idx],1-v[idx]])-1
        side=ev.argmax(1)
        pick=ev.max(1)>=.05
        profit=np.where(side==1-y[idx],odds[np.arange(len(idx)),side]-1,-1)
        summary.update(sim_count=int(pick.sum()),sim_net=float(profit[pick].sum()))
    print('SCORES OU',json.dumps(summary))
    l.booster_.save_model('out/ou_light.txt')
    c.save_model('out/ou_cat.cbm')
    json.dump(summary,open('out/totals.json','w'),indent=2)
    np.savez_compressed('out/ou.npz',p=v,y=y,components=q,keys=np.array([[r[1],*r[8:]] for r in test]))
