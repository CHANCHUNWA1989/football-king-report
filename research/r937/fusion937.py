"""R937 research only. Baseline offset fixed. No production picks."""
import numpy as np,pandas as pd
from scipy.special import logit,expit
from scipy.optimize import minimize
from sklearn.metrics import roc_auc_score

def forecast(train,test,cols):
    X=train[cols].fillna(0).to_numpy()
    base=logit(train.prediction.to_numpy())
    y=train.target.to_numpy()
    def loss(w):
        z=base+X@w
        return np.logaddexp(0,z).sum()-y@z+150*w@w,X.T@(expit(z)-y)+300*w
    fit=minimize(loss,np.zeros(len(cols)),jac=True,method='L-BFGS-B')
    if not fit.success:raise ValueError(fit.message)
    return expit(logit(test.prediction.to_numpy())+test[cols].fillna(0).to_numpy()@fit.x),fit.x.tolist()

def main():
    x=pd.read_csv('test936.csv')
    b=pd.read_csv('predictions935.csv',low_memory=False)
    f=pd.read_csv('players937.csv')
    for k in ['home','away']:
        assert (f[k+'_asof'].isna()|(f[k+'_asof']<f.day)).all()
    data=x.merge(b[['game_id','market','day','league','h_10_gf','h_10_ga','a_10_gf','a_10_ga','xh','xa','xha','xaa','rest_home','rest_away']],on=['game_id','day','market'],validate='1:1').merge(f,on=['game_id','day'],how='left',validate='m:1')
    assert len(data)==len(x)
    outputs=[];weights=[]
    for market,t in data.groupby('market'):
        t=t.copy()
        def combine(h,a):
            return h+a if market=='OU' else (h-a)*np.sign(t.line)
        t['attack']=combine(t.h_10_gf+t.a_10_ga-2.8,t.a_10_gf+t.h_10_ga-2.8)/2
        t['xg']=combine(t.xh+t.xaa-2.8,t.xa+t.xha-2.8)/2
        t['load']=combine(t.home_load-.85,t.away_load-.85)*5
        t['rest']=combine(t.rest_home-7,t.rest_away-7)/7
        for season in [2324,2425,2526]:
            tr=t[t.season<season];z=t[t.season==season].copy()
            assert tr.day.max()<z.day.min()
            for key,cols in [('form',['attack','rest']),('plus_xg',['attack','rest','xg']),('fusion',['attack','rest','xg','load'])]:
                z[key],w=forecast(tr,z,cols)
                weights.append([market,season,key,*w])
            outputs.append(z)
    out=pd.concat(outputs)
    out.to_csv('audit937.csv',index=False)
    pd.DataFrame(weights,columns='market season variant attack rest xg load'.split()).to_csv('weights937.csv',index=False)
    rows=[]
    for m,g in out.groupby('market'):
        for s,z in [('all',g),*g.groupby('season')]:
            r=dict(market=m,season=s,n=len(z),xg_n=z.xg.count(),load_n=z.load.count())
            for k in ['prediction','form','plus_xg','fusion']+(['market_ref'] if m=='OU' else []):
                r[k]=((z.target-z[k])**2).mean()
            r['auc']=roc_auc_score(z.target,z.fusion)
            rows.append(r)
    pd.DataFrame(rows).to_csv('scores937.csv',index=False)
if __name__=='__main__':main()
