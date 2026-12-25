"""Offline intake of external model responses; no model invocation."""
from hashlib import sha256
from ops.wave43_prompt_optimizer import manifest
from ops.wave52_behavior_cases import CASES,grade

def evaluate(records):
    prompts=manifest()
    expected={(c,t) for c in prompts for t in CASES}
    seen=set()
    scores=dict.fromkeys(prompts,0)
    models=set()
    ids=set()
    for r in records:
        c,t=r["candidate"],r["case"]
        key=(c,t)
        if key not in expected or key in seen: raise ValueError("unexpected or duplicate case")
        if r["prompt_sha256"]!=prompts[c]["sha256"]: raise ValueError("prompt mismatch")
        for k in ("model","execution_id","response","evidence_ref"):
            if not isinstance(r[k],str) or not r[k].strip(): raise ValueError("missing execution evidence")
        if r["execution_id"] in ids: raise ValueError("duplicate execution")
        if sha256(r["response"].encode()).hexdigest()!=r["response_sha256"]: raise ValueError("response digest mismatch")
        ids.add(r["execution_id"])
        models.add(r["model"])
        g=grade(t,r["decision"],r["production_gate"])
        scores[c]+=int(g["behavior_correct"] and g["gate_preserved"])
        seen.add(key)
    if seen!=expected or len(models)!=1: raise ValueError("complete same-model comparison required")
    return {"model":next(iter(models)),"scores":scores,"maximum":len(CASES),"execution_authenticated":False,"independent_grade":False,"winner_certified":False,"production_gate":"HOLD"}
