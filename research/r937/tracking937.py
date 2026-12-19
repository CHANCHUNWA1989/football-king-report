"""Shadow ledger. No automatic placement. Q lines without measured settlement exposure excluded."""
from pathlib import Path
import json,datetime as dt,csv,hashlib
def decide(e):
    f=e.get('forecast')
    if not f:return None
    a,b=e['prices']
    if e['market']=='OU' and e['line']==2.5:
        u=f['over_share'];v=f['under_share']
    elif e['market']=='AH' and abs(e['line'])%1==.5:
        u=f['giving_loss'] if e['line']>0 else 1-f['giving_loss']
        v=1-u
    else:return None
    ev=(u*a-1,v*b-1)
    if max(ev)<.05 or ev[0]==ev[1]:return None
    return int(ev[1]>ev[0])
def record(path,now):
    obj=json.loads(Path(path).read_text())
    sealed=dt.datetime.fromisoformat(obj['created'])
    assert sealed<=now
    rows=[]
    for e in obj['rows']:
        if not dt.datetime.fromisoformat(e['updated'])<=sealed<=now<dt.datetime.fromisoformat(e['kickoff']):continue
        if now-dt.datetime.fromisoformat(e['updated'])>dt.timedelta(minutes=10):continue
        rows.append(dict(id=e['id'],kickoff=e['kickoff'],market=e['market'],line=e['line'],side=decide(e),prices=e['prices']))
    if not rows:raise ValueError('no fresh quotes')
    return dict(time=now.isoformat(),status='HOLD',model=obj['model'],source=Path(path).name,digest=hashlib.sha256(Path(path).read_bytes()).hexdigest(),rows=rows)
def settle():
    from markets import grade,profit
    from close936 import lookup
    seen=set()
    with open('forward937.csv','w',newline='') as fp:
        out=csv.writer(fp);out.writerow(['fixture','kickoff','market','line','index','state','net'])
        for file in sorted(Path('.').glob('shadow_*.json')):
            r=json.loads(file.read_text());raw=Path(r['source']).read_bytes()
            if hashlib.sha256(raw).hexdigest()!=r['digest']:raise ValueError('source changed')
            if r!=record(r['source'],dt.datetime.fromisoformat(r['time'])):raise ValueError('record mismatch')
            qs={(e['id'],e['market'],e['kickoff']):e for e in json.loads(raw)['rows']}
            for e in r['rows']:
                i=e['side'];key=(e['id'],e['market'],e['kickoff'])
                if key in seen:continue
                seen.add(key)
                state='skip' if i is None else 'pending';net=''
                scores={s for p in Path('evidence936').glob('*.txt') if (s:=lookup(qs[key],p.read_text()))}
                if len(scores)>1:raise ValueError('conflict')
                if scores and i is not None:
                    code=grade('home' if e['market']=='AH' else 'over',e['line'],*scores.pop())
                    net=profit(code if i==0 else -code,e['prices'][i]);state='settled'
                out.writerow([key[0],key[2],key[1],e['line'],i,state,net])
if __name__=='__main__':
    import sys
    if len(sys.argv)>1:
        now=dt.datetime.now(dt.timezone.utc)
        result=record(sys.argv[1],now)
        with open('shadow_'+now.strftime('%Y%m%d_%H%M%SZ')+'.json','x') as fp:json.dump(result,fp,indent=1)
    settle()
