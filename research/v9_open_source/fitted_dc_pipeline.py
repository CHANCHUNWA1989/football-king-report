"""Cutoff-safe research-only fitted rho -> Dixon-Coles 1X2 pipeline.

Caller supplies historical pre-match rates and a target match's pre-match rates.
No market data, production publishing, or out-of-sample performance claim.
"""
from datetime import datetime, timezone
from rho_fitting import fit_rho
from research_model_router import predict_research_1x2


def forecast_with_fitted_rho(history, *, captured_utc, kickoff_utc,
                             home_rate, away_rate, candidates=None):
    if not isinstance(captured_utc, datetime) or captured_utc.tzinfo is None:
        raise ValueError("aware capture timestamp required")
    if not isinstance(kickoff_utc, datetime) or kickoff_utc.tzinfo is None:
        raise ValueError("aware kickoff timestamp required")
    if captured_utc.astimezone(timezone.utc) >= kickoff_utc.astimezone(timezone.utc):
        raise ValueError("forecast must precede kickoff")
    fitted = fit_rho(history, captured_utc=captured_utc, candidates=candidates)
    prediction = predict_research_1x2(
        method="dixon_coles_tau", home_rate=home_rate, away_rate=away_rate,
        rho=fitted["rho"])
    return {"method": prediction["method"], "probs": prediction["probs"],
            "rho": fitted["rho"], "training_count": fitted["training_count"],
            "captured_utc": captured_utc.astimezone(timezone.utc).isoformat(),
            "kickoff_utc": kickoff_utc.astimezone(timezone.utc).isoformat(),
            "research_only": True, "promotion_eligible": False,
            "historical_rates_provenance_verified": False}
