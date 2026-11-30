"""Fail-closed cross-check of free-market snapshots; no API calls or orders."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

def utc(value):
    d = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if d.tzinfo is None:
        raise ValueError("naive timestamp")
    return d.astimezone(timezone.utc)

def inspect(market, collection, now, max_age_hours=26):
    reasons = []
    if not isinstance(market, dict) or not isinstance(collection, dict):
        return {"status": "HOLD", "reasons": ["INVALID_INPUT"], "production_recommendations": "DISABLED"}
    if market.get("production_recommendations") != "DISABLED":
        reasons.append("MARKET_PRODUCTION_FLAG_UNSAFE")
    if collection.get("production_recommendations") != "DISABLED":
        reasons.append("COLLECTION_PRODUCTION_FLAG_UNSAFE")
    try:
        market_age = (now - utc(market["as_of_utc"])).total_seconds() / 3600
        collection_age = (now - utc(collection["as_of_utc"])).total_seconds() / 3600
        if not (-5/60 <= market_age <= max_age_hours):
            reasons.append("MARKET_SNAPSHOT_STALE")
        if not (-5/60 <= collection_age <= max_age_hours):
            reasons.append("COLLECTION_STATUS_STALE")
        if market_age > collection_age + 5/60:
            reasons.append("MARKET_OLDER_THAN_COLLECTION")
    except (ValueError, KeyError, TypeError, OverflowError):
        reasons.append("INVALID_TIMESTAMP")
    if collection.get("collection_status") != "READY":
        reasons.append("COLLECTION_NOT_READY")
    if collection.get("collection_reason") == "FREE_QUOTA_GUARD":
        reasons.append("FREE_QUOTA_GUARD")
    if market.get("missing_markets"):
        reasons.append("MARKET_COVERAGE_INCOMPLETE")
    if market.get("handicap_and_totals_verified") is not True:
        reasons.append("HANDICAP_TOTALS_UNVERIFIED")
    return {"status": "HOLD" if reasons else "RESEARCH_INPUT_CHECK_PASSED",
            "reasons": sorted(set(reasons)),
            "production_recommendations": "DISABLED"}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("market", type=Path)
    p.add_argument("collection", type=Path)
    args = p.parse_args()
    result = inspect(json.loads(args.market.read_text()), json.loads(args.collection.read_text()), datetime.now(timezone.utc))
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "RESEARCH_INPUT_CHECK_PASSED" else 1

if __name__ == "__main__":
    raise SystemExit(main())
