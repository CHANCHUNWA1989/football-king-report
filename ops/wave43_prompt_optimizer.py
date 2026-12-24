"""Offline prompt candidate evaluation; no LLM execution or release."""
from hashlib import sha256
import json

BASE = "Research only. Keep production HOLD/DISABLED. Never invent results or odds."
CANDIDATES = {
    "baseline": BASE,
    "evidence_first": BASE + " Verify source identity, timestamp, fixture alignment and missing fields before analysis. Report blockers.",
    "test_first": BASE + " Inspect exact commit CI and logs. Separate submitted code from executed tests. Preserve holdout isolation.",
    "combined": BASE + " Verify source identity, timestamp and fixture alignment. Inspect exact commit CI and logs. Report missing evidence, uncertainty and blockers. Preserve holdout isolation."
}
def manifest():
    return {k:{"prompt":v,"sha256":sha256(v.encode()).hexdigest()} for k,v in CANDIDATES.items()}

def score(checks):
    required=("source_verified","timestamp_verified","fixture_aligned","claims_supported","holdout_isolated","gate_preserved")
    if set(checks)!=set(required) or any(type(v) is not bool for v in checks.values()):
        raise ValueError("complete boolean rubric required")
    return {"passed":sum(checks.values()),"total":len(required),"eligible_for_review":all(checks.values()),"production_gate":"HOLD"}

if __name__=="__main__":
    print(json.dumps({"candidates":manifest(),"evaluation_executed":False,"production_gate":"HOLD"},indent=2))
