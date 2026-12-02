"""Research-only common 1X2 interface for fitted models and Dixon-Coles tau.

The fixed tau route uses externally supplied rho.
"""
from dixon_coles_correction import corrected_1x2
from penaltyblog_adapter import predict_fitted_bivariate_poisson, predict_poisson_1x2


FITTED_MODELS = {
    "penaltyblog_poisson": predict_poisson_1x2,
    "penaltyblog_bivariate_poisson": predict_fitted_bivariate_poisson,
}


def predict_research_1x2(*, method, model=None, home_team=None, away_team=None,
                         home_rate=None, away_rate=None, rho=None):
    if isinstance(method, str) and method in FITTED_MODELS:
        if model is None or not home_team or not away_team:
            raise ValueError("fitted model and both teams required")
        result = FITTED_MODELS[method](model, home_team, away_team)
        rho_fitted = None
    elif method == "dixon_coles_tau":
        if home_rate is None or away_rate is None or rho is None:
            raise ValueError("home_rate, away_rate, rho required")
        result = corrected_1x2(home_rate, away_rate, rho)
        rho_fitted = result.get("rho_fitted", False)
    else:
        raise ValueError("unsupported research model")
    return {"method": method, "probs": result["probs"],
            "research_only": True, "promotion_eligible": False,
            "rho_fitted": rho_fitted}
