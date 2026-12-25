"""Offline scoring core; no reserved archive access."""
from ops.wave24_metrics import evaluate
WEIGHTS={"fusion":(.4,.3,.3),"catboost":(1.,0.,0.),"legacy":(0.,.8,.2)}
def score(records, expected_n=1826):
    rows=list(records)
    if len(rows)!=expected_n or len({r[0] for r in rows})!=expected_n:
        raise ValueError("fixture count or duplicate")
    for fixture,y,c,e,p in rows:
        if not isinstance(fixture,tuple) or len(fixture)!=4:
            raise ValueError("fixture identity")
        for q in (c,e,p):
            evaluate([(q,y)])
    results={}
    for name,w in WEIGHTS.items():
        results[name]=evaluate((tuple(sum(w[k]*ps[k][j] for k in range(3)) for j in range(3)),y) for _,y,*ps in rows)
    return {"metrics":results,"fusion_lower_log_loss":all(results["fusion"]["log_loss"]<results[k]["log_loss"] for k in ("catboost","legacy")),"production_gate":"HOLD","research_only":True}
def require_release(*,structural_verified,independent_source_verified,code_frozen):
    if not all(v is True for v in (structural_verified,independent_source_verified,code_frozen)):
        raise RuntimeError("reserved evaluation blocked")
