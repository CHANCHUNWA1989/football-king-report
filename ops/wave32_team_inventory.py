import csv,json,sys
from pathlib import Path
from ops.wave32_crosscheck import LEAGUES
def run(csv_root):
    result={}
    for league,code in LEAGUES.items():
        matches=json.loads(Path("research/wave25_fresh_history/2021-22",league+".json").read_bytes())["matches"]
        with Path(csv_root,code+".csv").open(encoding="utf-8-sig",newline="") as f:
            rows=[r for r in csv.DictReader(f) if r.get("Date")]
        result[league]={"openfootball":sorted({m[k] for m in matches for k in ("team1","team2")}),"football_data":sorted({r[k] for r in rows for k in ("HomeTeam","AwayTeam")})}
    return result
if __name__=="__main__":
    print(json.dumps(run(sys.argv[1]),ensure_ascii=False,indent=2))
