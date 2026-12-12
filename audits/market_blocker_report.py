"""Read-only incident report: distinguish successful collector runs from usable odds."""
import argparse
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from inspect_market_freshness import inspect, utc

def report(market, collection, now):
    gate = inspect(market, collection, now)
    def age(data):
        try:
            return round((now - utc(data["as_of_utc"])).total_seconds() / 3600, 2)
        except (KeyError, TypeError, ValueError, OverflowError):
            return None
    if not isinstance(market, dict):
        market = {}
    if not isinstance(collection, dict):
        collection = {}
    quota = collection.get("quota")
    if not isinstance(quota, dict):
        quota = {}
    hkt = timezone(timedelta(hours=8))
    return {
        "schema": "football-king-offline-market-blocker-v1",
        "checked_at_utc": now.astimezone(timezone.utc).isoformat(),
        "checked_at_hkt": now.astimezone(hkt).isoformat(),
        "market_age_hours": age(market),
        "collection_status_age_hours": age(collection),
        "collection_status": collection.get("collection_status"),
        "collection_reason": collection.get("collection_reason"),
        "quota_used": quota.get("used"),
        "quota_remaining": quota.get("remaining"),
        "quota_last": quota.get("last"),
        "market_events": market.get("event_count"),
        "market_as_of_utc": market.get("as_of_utc"),
        "collection_as_of_utc": collection.get("as_of_utc"),
        "research_gate": gate["status"],
        "blockers": gate["reasons"],
        "production_recommendations": "DISABLED",
        "collector_success_does_not_imply_fresh_market": True,
    }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--market", type=Path, default=Path("market/latest.json"))
    parser.add_argument("--collection", type=Path, default=Path("market/collection_status.json"))
    parser.add_argument("--output", type=Path, help="Optional JSON evidence receipt path")
    args = parser.parse_args()
    market = json.loads(args.market.read_text(encoding="utf-8"))
    collection = json.loads(args.collection.read_text(encoding="utf-8"))
    payload = json.dumps(report(market, collection, datetime.now(timezone.utc)), sort_keys=True) + "\n"
    print(payload, end="")
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
