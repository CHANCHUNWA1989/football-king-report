"""Review intake only: does not launch agents or authenticate identities."""
ROLES=("execution","data","math","safety","supervisor")
def review(records,revision):
    if not isinstance(revision,str) or len(revision)!=64 or any(c not in "0123456789abcdef" for c in revision):
        raise ValueError("invalid revision digest")
    seen={}
    identities=set()
    for r in records:
        role=r["role"]
        if role not in ROLES or role in seen or r["revision"]!=revision:
            raise ValueError("invalid review scope")
        identity=r["reviewer"]
        if not isinstance(identity,str) or not identity.strip() or identity in identities:
            raise ValueError("distinct reviewer identifiers required")
        if type(r["passed"]) is not bool or not isinstance(r["evidence"],str) or not r["evidence"].strip():
            raise ValueError("invalid review evidence")
        identities.add(identity)
        seen[role]=r["passed"]
    return {"missing":[r for r in ROLES if r not in seen],"failed":[r for r in ROLES if seen.get(r) is False],"unanimous_claim":len(seen)==5 and all(seen.values()),"identity_authenticated":False,"independent_review_verified":False,"auto_promote":False,"production_gate":"HOLD"}
