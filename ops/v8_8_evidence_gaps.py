"""V8.8 actionable evidence-gap report. Diagnostic only; never authenticates samples."""
import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

INPUTS = ("production_gate", "free_source_failover", "research_selections", "status")

def build(docs, now=None):
    now = now or datetime.now(timezone.utc)
    missing = sorted(set(INPUTS) - set(docs))
    blockers = Counter()
    for name in missing:
        blockers["MISSING_" + name.upper()] += 1
    gate = docs.get("production_gate") or {}
    failover = docs.get("free_source_failover") or {}
    selections = docs.get("research_selections") or {}
    if gate.get("authenticated_forward_admission_implemented") is not True:
        blockers["AUTHENTICATED_ADMISSION_NOT_ESTABLISHED"] += 1
    if gate.get("authenticated_forward_samples") not in (0, None):
        blockers["UNVERIFIED_AUTHENTICATED_SAMPLE_CLAIM"] += 1
    if failover.get("status") == "NO_VERIFIED_SCHEDULE_SOURCE":
        blockers["NO_VERIFIED_SCHEDULE_SOURCE"] += 1
    if failover.get("status") not in ("PRIMARY_SCHEDULE_ONLY", "BACKUP_SCHEDULE_ONLY", "NO_VERIFIED_SCHEDULE_SOURCE"):
        blockers["INVALID_FAILOVER_STATUS"] += 1
    if selections.get("market_prices_are_not_executable") is True:
        blockers["EXECUTABLE_MARKET_PROVENANCE_UNVERIFIED"] += 1
    elif selections.get("market_prices_are_not_executable") is not False:
        blockers["MARKET_EXECUTABILITY_STATUS_MISSING"] += 1
    if selections.get("model_is_uncalibrated") is True:
        blockers["MODEL_CALIBRATION_PROVENANCE_UNVERIFIED"] += 1
    elif selections.get("model_is_uncalibrated") is not False:
        blockers["MODEL_CALIBRATION_STATUS_MISSING"] += 1
    for key in gate.get("failed_conditions", []) if isinstance(gate.get("failed_conditions"), list) else []:
        if isinstance(key, str) and key.strip():
            blockers["GATE_" + key[:80].upper()] += 1
    actions = {
        "NO_VERIFIED_SCHEDULE_SOURCE": "Collect a fresh licensed fixture snapshot and cross-check kickoff identity.",
        "AUTHENTICATED_ADMISSION_NOT_ESTABLISHED": "Implement independent archive/result attestation before counting any formal samples.",
        "UNVERIFIED_AUTHENTICATED_SAMPLE_CLAIM": "Quarantine claimed authenticated counts until independent evidence is inspected.",
        "EXECUTABLE_MARKET_PROVENANCE_UNVERIFIED": "Archive licensed bookmaker, market, price, collection time and executable status.",
        "MODEL_CALIBRATION_PROVENANCE_UNVERIFIED": "Run leakage-free forward calibration with independently confirmed outcomes.",
    }
    return {"schema": "football-king-v8-8-gap-report-v1",
            "as_of_utc": now.isoformat(),
            "status": "HOLD",
            "production_recommendations": "DISABLED",
            "authenticated_samples": 0,
            "diagnostic_only": True,
            "missing_documents": missing,
            "blocker_counts": dict(sorted(blockers.items())),
            "next_actions": [{"blocker": k, "action": actions.get(k, "Investigate the named source or qualification gate and attach independent evidence.")}
                             for k in sorted(blockers)]}

def publish(site):
    site = Path(site)
    docs = {}
    for name in INPUTS:
        try:
            doc = json.loads((site / (name + ".json")).read_text(encoding="utf-8"))
            if isinstance(doc, dict):
                docs[name] = doc
        except (OSError, ValueError, UnicodeError):
            pass
    report = build(docs)
    (site / "v8_8_evidence_gaps.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--site", required=True)
    print(json.dumps(publish(p.parse_args().site), ensure_ascii=False))
