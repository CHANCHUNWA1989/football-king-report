"""Research-only, fail-closed skill selection."""
import json
from pathlib import Path

def select_skill(role, health, registry=None):
    if not isinstance(role, str) or not isinstance(health, dict):
        return None
    if registry is None:
        try:
            registry = json.loads(Path(__file__).with_name("skill_registry.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
    if not isinstance(registry, dict):
        return None
    if registry.get("mode") != "research" or registry.get("production_gate") != "HOLD" or registry.get("allow_paid") is not False or registry.get("allow_live_actions") is not False:
        return None
    skills = registry.get("skills")
    if not isinstance(skills, list):
        return None
    ids = set()
    for skill in skills:
        if not isinstance(skill, dict) or not isinstance(skill.get("id"), str) or not skill["id"] or skill["id"] in ids:
            return None
        ids.add(skill["id"])
    roles = [role] + (["retrieval_fallback"] if role == "retrieval" else [])
    for candidate_role in roles:
        for skill in skills:
            if skill.get("role") != candidate_role or skill.get("status") != "verified":
                continue
            state = health.get(skill["id"], {})
            if isinstance(state, dict) and all(state.get(k) is True for k in ("adapter_verified", "free_quota_verified", "source_timestamp_verified", "healthy")):
                return skill["id"]
    return None
