import csv,json,sys
from pathlib import Path
from datetime import datetime
from collections import Counter
LEAGUES={"en.1":"E0","es.1":"SP1","de.1":"D1","it.1":"I1","fr.1":"F1"}
def norm(s): return " ".join(s.casefold().split())
def run(csv_root):
    root=Path("research/wave25_fresh_history/2021-22")
    result={}
    for league,code in LEAGUES.items():
        index={}
        with (Path(csv_root)/(code+".csv")).open(encoding="utf-8-sig",newline="") as f:
            for r in csv.DictReader(f):
                if not r.get("Date"): continue
                d=datetime.strptime(r["Date"],"%d/%m/%Y").date().isoformat()
                k=(d,norm(r["HomeTeam"]),norm(r["AwayTeam"]))
                if k in index: raise ValueError("duplicate external fixture")
                index[k]=(int(r["FTHG"]),int(r["FTAG"]))
        counts=Counter()
        unmatched=[]
        for m in json.loads((root/(league+".json")).read_bytes())["matches"]:
            k=(m["date"],norm(m["team1"]),norm(m["team2"]))
            if k not in index:
                counts["unmatched"]+=1
                unmatched.append(k)
            elif tuple(m["score"]["ft"])==index[k]: counts["matched"]+=1
            else: counts["conflict"]+=1
        result[league]={"counts":dict(counts),"unmatched_examples":unmatched[:5]}
    return {"leagues":result,"independent_source_verified":False,"note":"Exact-name preliminary comparison only; provenance and aliases require review.","production_gate":"HOLD"}
if __name__=="__main__":
    print(json.dumps(run(sys.argv[1]),indent=2,allow_nan=False))
