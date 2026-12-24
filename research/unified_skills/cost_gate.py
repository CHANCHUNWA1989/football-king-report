"""Research cost gate. Unknown or stale pricing always denies execution."""
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

def allow_request(evidence, now=None):
    if not isinstance(evidence, dict):
        return False
    if evidence.get("account_tier_verified") is not True or evidence.get("endpoint_verified") is not True or evidence.get("no_overage_verified") is not True:
        return False
    if evidence.get("provider") not in ("firecrawl", "tinyfish", "context7"):
        return False
    try:
        now = now or datetime.now(timezone.utc)
        checked = datetime.fromisoformat(evidence["checked_at"].replace("Z", "+00:00"))
        age = (now - checked).total_seconds()
        cost = Decimal(str(evidence["maximum_cost_usd"]))
        return 0 <= age <= 300 and cost.is_finite() and cost == 0
    except (KeyError, TypeError, ValueError, AttributeError, InvalidOperation, OverflowError):
        return False
