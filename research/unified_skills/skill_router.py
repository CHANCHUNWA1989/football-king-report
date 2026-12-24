"""Research-only skill selection; never invokes external services."""
import json
from pathlib import Path

def select_skill(role, health, registry=None):
    if registry is None:
        registry = json.loads(Path(__file__).with_name("skill_registry.json").read_text())
    if registry.get("mode") != "research" or registry.get("production_gate") != "HOLD" or registry.get("allow_paid") is not False or registry.get("allow_live_actions") is not False:
        return None
    roles = [role]
    if role == "retrieval":
        roles.append("retrieval_fallback")
    for candidate_role in roles:
        for skill in registry.get("skills", []):
            if skill.get("role") != candidate_role or skill.get("status") != "verified":
                continue
            state = health.get(skill["id"], {})
            if all(state.get(k) is True for k in ("adapter_verified", "free_quota_verified", "source_timestamp_verified", "healthy")):
                return skill["id"]
    return None
