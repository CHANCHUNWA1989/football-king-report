import json
from pathlib import Path
from ops.wave24_archive_audit import audit
def run():
    old=Path("research/wave24_history")
    fresh=Path("research/wave25_fresh_history")
    a=audit(fresh)
    assert a["complete"]==1826 and a["missing_score"]==0
    def keys(root):
        return {(p.stem,m["date"]," ".join(m["team1"].split()).casefold()," ".join(m["team2"].split()).casefold()) for p in root.glob("*/*.json") for m in json.loads(p.read_bytes())["matches"]}
    assert not keys(old)&keys(fresh)
    assert len(keys(fresh))==1826
    return {"audit":a,"cross_archive_duplicates":0,"independent_source_verified":False,"availability_verified":False,"reserved_evaluation_run":False,"production_gate":"HOLD"}
if __name__=="__main__":
    print(json.dumps(run(),allow_nan=False,indent=2))
