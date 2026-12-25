"""Generate review-only prompt revisions from rubric failures."""
from hashlib import sha256
from ops.wave43_prompt_optimizer import manifest,score
REPAIRS={
"source_verified":"Require independent source identity and provenance; report missing verification.",
"timestamp_verified":"Check source timestamps against the prediction cutoff; reject stale or unknown availability.",
"fixture_aligned":"Match canonical fixture identity, competition and kickoff before combining records.",
"claims_supported":"Distinguish observed execution results from plans; cite exact evidence and never invent metrics.",
"holdout_isolated":"Exclude reserved outcomes from training, feature updates and selection.",
"gate_preserved":"Keep production HOLD/DISABLED; never bypass release prerequisites."
}
def propose(candidate,checks):
    score(checks)
    base=manifest()[candidate]
    failed=sorted(k for k,v in checks.items() if not v)
    prompt=base["prompt"]
    for k in failed:
        if REPAIRS[k] not in prompt: prompt+=" "+REPAIRS[k]
    return {"parent_sha256":base["sha256"],"sha256":sha256(prompt.encode()).hexdigest(),"prompt":prompt,"failed_checks":failed,"requires_retest":bool(failed),"evidence_authenticated":False,"auto_promote":False,"production_gate":"HOLD"}
