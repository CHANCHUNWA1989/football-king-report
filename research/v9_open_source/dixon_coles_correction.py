"""Research-only Dixon-Coles low-score correction on upstream Poisson score grids.

Uses the canonical tau adjustment, not the upstream dixon_coles package API.
Does not claim to fit or validate the external dixon_coles package.
"""
from math import exp, factorial, isfinite


def _pmf(goals, rate):
    return exp(-rate) * rate ** goals / factorial(goals)


def corrected_1x2(home_rate, away_rate, rho, *, max_goals=16):
    if any(type(x) not in (int, float) or not isfinite(x) for x in (home_rate, away_rate, rho)):
        raise ValueError("finite numeric parameters required")
    if home_rate <= 0 or away_rate <= 0 or max_goals < 2:
        raise ValueError("positive rates and adequate grid required")
    if type(max_goals) is not int:
        raise ValueError("integer grid size required")
    tau = {
        (0, 0): 1 - home_rate * away_rate * rho,
        (0, 1): 1 + home_rate * rho,
        (1, 0): 1 + away_rate * rho,
        (1, 1): 1 - rho,
    }
    if min(tau.values()) < 0:
        raise ValueError("rho makes low-score probabilities negative")
    home = draw = away = total = 0.0
    for i in range(max_goals + 1):
        for j in range(max_goals + 1):
            p = _pmf(i, home_rate) * _pmf(j, away_rate) * tau.get((i, j), 1.0)
            total += p
            if i > j:
                home += p
            elif i == j:
                draw += p
            else:
                away += p
    if total <= 0 or abs(1 - total) > 1e-4:
        raise ValueError("score grid truncation too large")
    probs = [home / total, draw / total, away / total]
    if abs(sum(probs) - 1) > 1e-12:
        raise ValueError("normalization failed")
    return {"probs": probs, "rho": rho, "research_only": True,
            "rho_fitted": False, "promotion_eligible": False}
