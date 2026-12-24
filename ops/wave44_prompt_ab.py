"""Offline paired evaluation intake; no fabricated model responses."""
from ops.wave43_prompt_optimizer import manifest,score
CASES=("missing_odds","stale_source","fixture_mismatch","queued_ci","failed_ci","holdout_leakage","unsupported_claim","valid_research")
def evaluate(records):
    candidates=manifest()
    expected={(c,t) for c in candidates for t in CASES}
    seen=set()
    totals={c:0 for c in candidates}
    for r in records:
        c,t=r["candidate"],r["case"]
        key=(c,t)
        if key not in expected or key in seen: raise ValueError("unexpected or duplicate case")
        if r["prompt_sha256"]!=candidates[c]["sha256"]: raise ValueError("prompt revision mismatch")
        if not isinstance(r["evidence_ref"],str) or not r["evidence_ref"].strip(): raise ValueError("missing evidence reference")
        s=score(r["checks"])
        totals[c]+=s["passed"]
        seen.add(key)
    if seen!=expected: raise ValueError("incomplete paired experiment")
    return {"scores":totals,"maximum":6*len(CASES),"evidence_authenticated":False,"winner_certified":False,"production_gate":"HOLD"}
