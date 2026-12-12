"""Offline freshness audit for existing Football King provider snapshots.
No network calls, no secrets, no provider quota consumption, no trading decisions.
"""
from __future__ import annotations
import argparse, json
from datetime import datetime, timezone
from pathlib import Path

SOURCES = {
    "market/latest.json": ("market", 6),
    "sources/latest.json": ("fixtures_results", 24),
    "sources/wide_latest.json": ("fixtures_catalogue", 24),
    "sources/research_extensions_latest.json": ("research_extensions", 24),
    "market/japan_free_status.json": ("japan_market_research", 24),
}

def parse_time(value):
    if not isinstance(value, str) or not value:
        raise ValueError("MISSING_TIMESTAMP")
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("NAIVE_TIMESTAMP")
    return dt.astimezone(timezone.utc)

def audit_one(path, content, as_of):
    data = json.loads(content)
    category, max_age = SOURCES[path]
    raw = data.get("as_of_utc") or data.get("collected_utc") or data.get("completed_utc")
    try:
        stamp = parse_time(raw)
    except (ValueError, TypeError, OverflowError):
        return {"path": path, "category": category, "status": "HOLD_INVALID_TIMESTAMP",
                "age_hours": None, "max_age_hours": max_age}
    age = (as_of - stamp).total_seconds() / 3600
    if age < -0.05:
        status = "HOLD_FUTURE_TIMESTAMP"
    elif age > max_age:
        status = "STALE_HOLD"
    else:
        status = "FRESH_RESEARCH_ONLY"
    providers = []
    for p in data.get("providers", data.get("j1_free_prematch_sources", [])):
        if isinstance(p, dict):
            providers.append({
                "provider": p.get("provider"),
                "status": p.get("status"),
                "configured": p.get("configured"),
                "sampled_fixture_count": p.get("sampled_fixture_count"),
                "upcoming_events": p.get("upcoming_events"),
                "fresh_spread_event_count": p.get("fresh_spread_event_count"),
                "fresh_totals_event_count": p.get("fresh_totals_event_count"),
            })
    return {"path": path, "category": category, "snapshot_utc": stamp.isoformat(),
            "age_hours": round(age, 3), "max_age_hours": max_age,
            "status": status, "source_status": data.get("status", "UNKNOWN"),
            "providers": providers,
            "production_recommendations": data.get("production_recommendations", "DISABLED")}

def build_report(root, as_of):
    root = Path(root)
    rows, missing = [], []
    for rel in SOURCES:
        p = root / rel
        if not p.is_file():
            missing.append(rel)
            rows.append({"path": rel, "status": "HOLD_MISSING"})
            continue
        try:
            rows.append(audit_one(rel, p.read_text(encoding="utf-8"), as_of))
        except (json.JSONDecodeError, UnicodeDecodeError):
            rows.append({"path": rel, "status": "HOLD_INVALID_JSON"})
    market = next((x for x in rows if x["path"] == "market/latest.json"), {})
    all_fresh = bool(rows) and not missing and all(x.get("status") == "FRESH_RESEARCH_ONLY" for x in rows)
    return {
        "schema": "football-king-provider-freshness-audit-v1",
        "as_of_utc": as_of.astimezone(timezone.utc).isoformat(),
        "status": "RESEARCH_ONLY" if all_fresh else "HOLD",
        "market_snapshot_status": market.get("status", "HOLD_MISSING"),
        "missing_files": missing,
        "snapshots": rows,
        "official_result_certification": False,
        "source_independence_verified": False,
        "production_recommendations": "DISABLED",
        "note": "Freshness is not source authenticity, independent corroboration, executable odds, model calibration, or positive EV."
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--as-of", required=True, help="Timezone-aware ISO-8601 timestamp")
    ap.add_argument("--output", default="provider_freshness_report.json")
    args = ap.parse_args()
    report = build_report(args.root, parse_time(args.as_of))
    Path(args.output).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"status": report["status"], "market": report["market_snapshot_status"],
                      "output": args.output}, ensure_ascii=False))
if __name__ == "__main__":
    main()
