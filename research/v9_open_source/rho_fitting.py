"""Research-only Dixon-Coles rho fitting from pre-cutoff final match scores.

Conditional on supplied pre-estimated goal rates. Does NOT fit team strengths,
does not use the upstream dixon_coles package, and cannot authorize promotion.
"""
from datetime import datetime, timezone
from math import log, isfinite
from dixon_coles_correction import corrected_1x2
from rate_provenance_gate import validate_rate_provenance


def _utc(x):
    if not isinstance(x, datetime) or x.tzinfo is None:
        raise ValueError("timezone-aware datetime required")
    return x.astimezone(timezone.utc)


def fit_rho(rows, *, captured_utc, candidates=None, rate_provenance=None):
    cutoff = _utc(captured_utc)
    rows = list(rows)
    if rate_provenance is None:
        raise ValueError("historical rate provenance mandatory for direct rho fit")
    evidence = list(rate_provenance)
    if len(evidence) != len(rows):
        raise ValueError("rate provenance/history count mismatch")
    validate_rate_provenance(evidence, captured_utc=cutoff)
    evidence_by_id = {r["fixture_id"]: r for r in evidence}
    history_ids = [r.get("fixture_id") if isinstance(r, dict) else None for r in rows]
    if any(not x for x in history_ids) or len(set(history_ids)) != len(rows) or set(history_ids) != set(evidence_by_id):
        raise ValueError("rate provenance/history IDs mismatch")
    for row in rows:
        source = evidence_by_id[row["fixture_id"]]
        if (_utc(row["kickoff_utc"]) != _utc(source["kickoff_utc"])
                or row.get("home_rate") != source["home_rate"]
                or row.get("away_rate") != source["away_rate"]):
            raise ValueError("rate provenance/history mismatch")
    if len(rows) < 30:
        raise ValueError("at least 30 historical results required")
    if candidates is None:
        candidates = [i / 100 for i in range(-20, 21)]
    candidates = list(candidates)
    if not candidates:
        raise ValueError("rho candidate grid required")
    from math import exp, factorial
    for row in rows:
        if not isinstance(row, dict) or any(k not in row for k in
            ("kickoff_utc", "final_available_utc", "home_goals", "away_goals", "home_rate", "away_rate")):
            raise ValueError("missing historical rate or result")
        if _utc(row["kickoff_utc"]) >= cutoff or _utc(row["final_available_utc"]) >= cutoff:
            raise ValueError("future result in rho fit")
        if any(type(row[k]) is not int or row[k] < 0 for k in ("home_goals", "away_goals")):
            raise ValueError("invalid final score")
        if any(type(row[k]) not in (int, float) or not isfinite(row[k]) or row[k] <= 0
               for k in ("home_rate", "away_rate")):
            raise ValueError("invalid historical goal rate")
    best = None
    for rho in candidates:
        if type(rho) not in (int, float) or not isfinite(rho):
            raise ValueError("invalid rho candidate")
        likelihood = 0.0
        for r in rows:
            h, a = r["home_rate"], r["away_rate"]
            i, j = r["home_goals"], r["away_goals"]
            tau = {(0, 0): 1-h*a*rho, (0, 1): 1+h*rho,
                   (1, 0): 1+a*rho, (1, 1): 1-rho}.get((i, j), 1.0)
            if tau <= 0:
                likelihood = float("-inf")
                break
            likelihood += -h + i*log(h) - sum(log(k) for k in range(1, i+1))
            likelihood += -a + j*log(a) - sum(log(k) for k in range(1, j+1))
            likelihood += log(tau)
        if best is None or likelihood > best[1]:
            best = (rho, likelihood)
    if not isfinite(best[1]):
        raise ValueError("no feasible rho")
    return {"rho": best[0], "training_count": len(rows), "research_only": True,
            "promotion_eligible": False, "conditional_on_supplied_rates": True}
