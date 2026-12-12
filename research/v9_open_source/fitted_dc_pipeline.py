"""Cutoff-safe research-only fitted rho -> Dixon-Coles 1X2 pipeline.

Caller supplies historical pre-match rates and a target match's pre-match rates.
No market data, production publishing, or out-of-sample performance claim.
"""
from datetime import datetime, timezone
from rho_fitting import fit_rho
from research_model_router import predict_research_1x2
from rate_provenance_gate import validate_rate_provenance


def forecast_with_fitted_rho(history, *, captured_utc, kickoff_utc,
                             home_rate, away_rate, candidates=None, rate_provenance=None):
    if not isinstance(captured_utc, datetime) or captured_utc.tzinfo is None:
        raise ValueError("aware capture timestamp required")
    if not isinstance(kickoff_utc, datetime) or kickoff_utc.tzinfo is None:
        raise ValueError("aware kickoff timestamp required")
    if captured_utc.astimezone(timezone.utc) >= kickoff_utc.astimezone(timezone.utc):
        raise ValueError("forecast must precede kickoff")
    if rate_provenance is None:
        raise ValueError("historical rate provenance is mandatory")
    history = list(history)
    evidence = list(rate_provenance)
    if len(history) != len(evidence):
        raise ValueError("history/provenance length mismatch")
    validation = validate_rate_provenance(evidence, captured_utc=captured_utc)
    history_ids = [r.get("fixture_id") for r in history]
    evidence_ids = [r["fixture_id"] for r in evidence]
    if any(not x for x in history_ids) or set(history_ids) != set(evidence_ids):
        raise ValueError("history/provenance fixture IDs do not match")
    indexed = {r["fixture_id"]: r for r in evidence}
    for row in history:
        source = indexed[row["fixture_id"]]
        if row["home_rate"] != source["home_rate"] or row["away_rate"] != source["away_rate"]:
            raise ValueError("historical rates differ from provenance")
    fitted = fit_rho(history, captured_utc=captured_utc, candidates=candidates,
                     rate_provenance=evidence)
    prediction = predict_research_1x2(
        method="dixon_coles_tau", home_rate=home_rate, away_rate=away_rate,
        rho=fitted["rho"])
    return {"method": prediction["method"], "probs": prediction["probs"],
            "rho": fitted["rho"], "training_count": fitted["training_count"],
            "captured_utc": captured_utc.astimezone(timezone.utc).isoformat(),
            "kickoff_utc": kickoff_utc.astimezone(timezone.utc).isoformat(),
            "research_only": True, "promotion_eligible": False,
            "historical_rates_provenance_verified": False,
            "rate_timestamp_checks_passed": validation["timestamp_checks_passed"]}
