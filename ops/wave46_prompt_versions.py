"""Research-only version decisions; no deployment side effects."""
from hashlib import sha256
from ops.wave44_prompt_ab import CASES
from ops.wave43_prompt_optimizer import score

def compare(active,challenger,old,new):
    for p in (active,challenger):
        if not isinstance(p,str) or not p.strip(): raise ValueError("invalid prompt")
    if set(old)!=set(CASES) or set(new)!=set(CASES): raise ValueError("paired cases required")
    a={k:score(v)["passed"] for k,v in old.items()}
    b={k:score(v)["passed"] for k,v in new.items()}
    regressions=[k for k in CASES if any(old[k][c] and not new[k][c] for c in old[k])]
    improved=sum(b.values())>sum(a.values())
    eligible=improved and not regressions and all(v==6 for v in b.values())
    return {"active_sha256":sha256(active.encode()).hexdigest(),"challenger_sha256":sha256(challenger.encode()).hexdigest(),"old_score":sum(a.values()),"new_score":sum(b.values()),"regressions":regressions,"decision":"review_candidate" if eligible else "retain_active","evidence_authenticated":False,"auto_promote":False,"production_gate":"HOLD"}
