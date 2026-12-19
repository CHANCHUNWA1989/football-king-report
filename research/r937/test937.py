from checks937 import test
from tracking937 import decide,record
import datetime as dt
from pathlib import Path
test()
e=dict(market='AH',line=-.5,prices=[2.,2.],forecast={'giving_loss':.2})
assert decide(e)==0 and decide(dict(e,line=.5))==1
assert decide(dict(e,line=-.75)) is None
e=dict(market='OU',line=2.5,prices=[1.9,1.9],forecast={'over_share':.5,'under_share':.5})
assert decide(e) is None
assert decide(dict(e,prices=[2.2,1.8]))==0
assert decide(dict(e,prices=[2.2,1.8],line=3.5)) is None
for f in Path('.').glob('sealed_*.json'):
    try:record(f,dt.datetime(2030,1,1,tzinfo=dt.timezone.utc))
    except ValueError:pass
    else:raise AssertionError('late quote')
print('OK: target isolation, direction, split market exclusion, stale rejection')
