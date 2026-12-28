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
    shots=defaultdict(list)
    dates=defaultdict(list)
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
            if season=='2627' and (d>datetime.date(2026,12,28) or not r.get('FTR')): continue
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
            try:
                hs,ast,ht,at=[int(r[col]) for col in ('HS','AS','HST','AST')]
                stat=(hs,ast,ht,at) if 0<=ht<=hs and 0<=at<=ast else None
            except (TypeError,KeyError,ValueError):
                stat=None
            rows.append((d,h,a,g,k,market,ou,stat))
        size=18 if league=='D1' or (league=='F1' and season>='2324') else 20
        teams={r[1] for r in rows}
        if season=='2627':
            assert len(rows)>0 and len({(r[1],r[2]) for r in rows})==len(rows)
            print('COVER',league,len(rows),max(r[0] for r in rows),sum(r[-1] is not None for r in rows))
        else:
            assert len(teams)==size and len(rows)==size*(size-1)
            assert {(r[1],r[2]) for r in rows}==set(itertools.permutations(teams,2))
        for day,group in itertools.groupby(sorted(rows,key=lambda x:x[0]),lambda x:x[0]):
            updates=[]
            for _,h,a,g,k,m,ou,stat in group:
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
                extra=[]
                for team in (h,a):
                    diffs=[(day-d).days for d in dates[team][-10:]]
                    assert all(i>0 for i in diffs)
                    extra.extend([min(30,diffs[-1]) if diffs else 30,sum(i<=7 for i in diffs),sum(i<=14 for i in diffs)])
                features=[]
                for team in (h,a):
                    for span in (5,10):
                        recent=[v for d,v in shots[team][-span:] if v is not None and (day-d).days<=365]
                        means=np.mean(recent,axis=0) if recent else [-1.]*4
                        features.extend([len(recent),*means,means[2]/max(1,means[0]),means[3]/max(1,means[1])])
                games.append((season,league,h,a,g,k))
                data.append((season,league,x,y,elo,m,int(g+k>=3),ou,str(day),h,a,extra,features))
                updates.append((h,a,g,k,20*(1-y/2-e),stat))
            for h,a,g,k,delta,stat in updates:
                shots[h].append((day,stat))
                shots[a].append((day,None if stat is None else (stat[1],stat[0],stat[3],stat[2])))
                rating[h]+=delta
                rating[a]-=delta
                dates[h].append(day)
                dates[a].append(day)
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

params={}
from scipy.special import logit,expit
def calibrate(Q,t):
    def predict(q,b):
        v=q@b[:3]
        return 1/(1+np.exp(-np.log(v/(1-v))/b[3]))
    def cost(b):
        v=predict(Q,b)
        return -np.mean(np.log(np.where(t,v,1-v)))+.002*np.sum((b[:3]-1/3)**2)
    fit=minimize(cost,[1/3]*3+[1.],method='SLSQP',bounds=[(0,1)]*3+[(.75,1.5)],constraints={'type':'eq','fun':lambda b:b[:3].sum()-1},tol=1e-9)
    assert fit.success

    return fit.x,predict
cache=[]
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
    X=[r[2]+r[11] for r in train]
    x=np.array([r[2]+r[11] for r in test])
    l=LGBMClassifier(n_estimators=80,num_leaves=7,learning_rate=.04,min_child_samples=80,random_state=42,n_jobs=2,verbosity=-1).fit(np.array(X),Y)
    c=CatBoostClassifier(iterations=100,depth=4,learning_rate=.05,random_seed=42,thread_count=2,verbose=False,allow_writing_files=False).fit(X,Y)


    extra=np.column_stack([totals,l.predict_proba(x)[:,1],c.predict_proba(x)[:,1]])
    X=[r[2]+r[11]+r[12] for r in train]
    x=np.array([r[2]+r[11]+r[12] for r in test])
    l=LGBMClassifier(n_estimators=80,num_leaves=7,learning_rate=.04,min_child_samples=80,random_state=42,n_jobs=2,verbosity=-1).fit(np.array(X),Y)
    c=CatBoostClassifier(iterations=100,depth=4,learning_rate=.05,random_seed=42,thread_count=2,verbose=False,allow_writing_files=False).fit(X,Y)


    shotq=np.column_stack([totals,l.predict_proba(x)[:,1],c.predict_proba(x)[:,1]])
    ix=[i for i,r in enumerate(test) if r[7] is not None]
    odds=np.array([test[i][7] for i in ix])
    m=odds[:,1]/odds.sum(1)
    group=np.array([test[i][1] for i in ix])
    if season<'2627':
        cache.append((q[ix],extra[ix],y[ix],m,group,shotq[ix]))
        continue
    Q,E,T,M,G,S=map(np.concatenate,zip(*cache))
    b,predict=calibrate(Q,T)
    baseline=predict(q[ix],b)
    b2,_=calibrate(E,T)
    rest=predict(extra[ix],b2)
    # Partially pooled league intercepts and market share fitted before current season.
    def adjust(p,g,w):
        return expit(logit(p)+np.array([w[leagues.index(lg)] for lg in g]))
    def ll(p,t):
        return -np.mean(np.log(np.where(t,p,1-p)))
    prev=predict(E,b2)
    offsets=minimize(lambda w:ll(adjust(prev,G,w),T)+.005*(w@w),np.zeros(5),method='BFGS')
    assert offsets.success
    prev=adjust(prev,G,offsets.x)
    adj=adjust(rest,group,offsets.x)
    blend=minimize(lambda w:ll(w[0]*M+(1-w[0])*prev,T),[.5],bounds=[(0,1)])
    assert blend.success
    w=float(blend.x[0])
    y=y[ix]
    def audit(p):
        ev=np.column_stack([p,1-p])*odds-1
        side=ev.argmax(1)
        pick=ev.max(1)>=.05
        net=np.where(side==1-y,odds[np.arange(len(y)),side]-1,-1)
        return [round(float(ll(p,y)),6),round(float(np.mean((p-y)**2)),6),int(pick.sum()),round(float(net[pick].sum()),2)]
    bs,_=calibrate(S,T)
    sp=predict(shotq[ix],bs)
    hist=predict(S,bs)
    sw=minimize(lambda a:ll(a[0]*M+(1-a[0])*hist,T),[.5],bounds=[(0,1)])
    assert sw.success
    alpha=float(sw.x[0])
    new=alpha*m+(1-alpha)*sp
    days=np.array([test[i][8] for i in ix])
    def interval(p,ref):
        diff=np.log(np.where(y,ref,1-ref)/np.where(y,p,1-p))
        groups=np.unique(days,return_inverse=True)[1]
        counts=np.bincount(groups)
        sums=np.bincount(groups,weights=diff)
        draws=np.random.default_rng(109).integers(len(counts),size=(3000,len(counts)))
        return np.quantile(sums[draws].sum(1)/counts[draws].sum(1),[.025,.975]).tolist()
    models=dict(shots=sp,new=new,old=baseline,rest=rest,league=adj,hybrid=w*m+(1-w)*adj,market=m)
    report=dict(gate='HOLD',executable_ev=None,reason='No timestamped tradable prices',train=len(train),calibration=len(T),test=len(test),paired=len(y),market_share=w,offsets=offsets.x.tolist(),weights=b2.tolist(),sources=sources,metrics=['LL','Brier','sim_n','sim_net'],scores={k:audit(v) for k,v in models.items()})
    report.update(shot_weights=bs.tolist(),new_market_share=alpha,shot_vs_rest=interval(sp,rest),new_vs_market=interval(new,m))
    print('SCORES',json.dumps({k:v for k,v in report.items() if k!='sources'}))
    report['dc']=params
    json.dump(report,open('out/audit.json','w'),indent=2)
    np.savez_compressed('out/replay.npz',y=y,keys=np.array([[test[i][1],*test[i][8:11]] for i in ix]),**models)
    l.booster_.save_model('out/light.txt')
    c.save_model('out/cat.cbm')
