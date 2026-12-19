from pathlib import Path
import pandas as pd, numpy as np,hashlib,json,sqlite3,sys
def extract(root):
    games=pd.read_sql("select game_id,day,home,away from (select rowid game_id,* from games) where league='E0'",sqlite3.connect('history.sqlite'))
    features=[];sources={}
    for season in ['2022-23','2023-24','2024-25']:
        f=Path(root)/(season+'.csv')
        p=pd.read_csv(f,low_memory=False)
        sources[season]=dict(url=f'https://raw.githubusercontent.com/vaastav/Fantasy-Premier-League/master/data/{season}/gws/merged_gw.csv',sha256=hashlib.sha256(f.read_bytes()).hexdigest())
        p['day']=p.kickoff_time.str[:10]
        p.team=p.team.replace({'Spurs':'Tottenham','Man Utd':'Man United','Sheffield Utd':'Sheffield United'})
        last={}
        for (day,fixture),group in p.sort_values('day').groupby(['day','fixture']):
            sides=[group[group.was_home==flag] for flag in (True,False)]
            if any(b.team.nunique()!=1 for b in sides):continue
            h,a=[b.team.iloc[0] for b in sides]
            hit=games[(games.day==day)&(games.home==h)&(games.away==a)]
            if len(hit)!=1:continue
            row={'game_id':int(hit.game_id.iloc[0]),'day':day}
            for team,b,k in zip((h,a),sides,('home','away')):
                # Prior game only. No same-match selection or minutes as predictors.
                if team in last:
                    d,v=last[team]
                    assert d<day
                    row[k+'_asof']=d
                    row[k+'_load']=v
                xi=b[b.starts==1]
                if xi.element.nunique()==len(xi)==11 and xi.minutes.between(0,130).all():
                    last[team]=(day,float(xi.minutes.clip(upper=90).sum()/990))
                else:last.pop(team,None)
            features.append(row)
    pd.DataFrame(features).to_csv('players937.csv',index=False)
    Path('player_sources.json').write_text(json.dumps(sources,indent=2))
if __name__=='__main__':extract(sys.argv[1])
