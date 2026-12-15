"""Research-only common 1X2 interface for Poisson and Dixon-Coles tau.

Dixon-Coles rho is externally supplied and NOT estimated by this adapter.
"""
from dixon_coles_correction import corrected_1x2
from penaltyblog_adapter import predict_1x2


def predict_research_1x2(*, method, model=None, home_team=None, away_team=None,
                         home_rate=None, away_rate=None, rho=None):
    if method == "penaltyblog_poisson":
        if model is None or not home_team or not away_team:
            raise ValueError("fitted model and both teams required")
        result = predict_1x2(model, home_team, away_team)
    elif method == "dixon_coles_tau":
        if home_rate is None or away_rate is None or rho is None:
            raise ValueError("home_rate, away_rate, rho required")
        result = corrected_1x2(home_rate, away_rate, rho)
    else:
        raise ValueError("unsupported research model")
    return {"method": method, "probs": result["probs"],
            "research_only": True, "promotion_eligible": False,
            "rho_fitted": result.get("rho_fitted", False) if method == "dixon_coles_tau" else None}
