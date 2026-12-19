import numpy as np,pandas as pd
from fusion937 import forecast
def test():
    tr=pd.DataFrame({'prediction':[.4,.5,.7,.8],'target':[0,1,0,1],'x':[1.,0.,-1.,2.]})
    a=forecast(tr,tr,['x'])[0]
    b=forecast(tr,tr.assign(target=1-tr.target),['x'])[0]
    assert np.array_equal(a,b) and np.all((a>0)&(a<1))
if __name__=='__main__':
    test()
    d=pd.read_csv('audit937.csv')
    assert len(d)==29949 and not d.duplicated(['market','game_id']).any()
    for k in ['home','away']:
        assert (d[k+'_asof'].isna()|(d[k+'_asof']<d.day)).all()
    for m,t in d.groupby('market'):
        diff=(t.prediction-t.target)**2-(t.fusion-t.target)**2
        blocks=diff.groupby(pd.to_datetime(t.day).dt.to_period('W')).agg(['sum','size']).values
        samples=blocks[np.random.default_rng(937).integers(len(blocks),size=(10000,len(blocks)))].sum(1)
        print(m,'Brier improvement quantiles',np.percentile(samples[:,0]/samples[:,1],[2.5,97.5]))
