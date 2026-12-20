"""R938 research-only settlement and EV for Asian handicap and totals.
All returns are net per unit stake; quarter lines split into adjacent half-stakes.
No live orders or production recommendations.
"""
from math import floor, isfinite

def _validate(line, odds):
    if not all(isfinite(float(v)) for v in (line, odds)) or odds <= 1:
        raise ValueError("invalid line/odds")
    if abs(line * 4 - round(line * 4)) > 1e-8:
        raise ValueError("line must be multiple of 0.25")

def split(line):
    _validate(line, 2.0)
    q = round(line * 4)
    if q % 2:
        lo = floor(line * 2) / 2
        return ((lo, .5), (lo + .5, .5))
    return ((line, 1.0),)

def _leg(net_margin, odds):
    if net_margin > 1e-9: return odds - 1
    if net_margin < -1e-9: return -1.0
    return 0.0

def net_return(market, side, line, odds, home_goals, away_goals):
    """AH line is signed handicap applied to home goals; OU line is total threshold.
    side: home/away for AH, over/under for OU.
    """
    _validate(line, odds)
    if min(home_goals, away_goals) < 0 or any(int(x) != x for x in (home_goals, away_goals)):
        raise ValueError("invalid score")
    if market == "AH" and side in ("home", "away"):
        sign = 1 if side == "home" else -1
        margin = home_goals - away_goals
        return sum(weight * _leg(sign * (margin + part), odds) for part, weight in split(line))
    if market == "OU" and side in ("over", "under"):
        sign = 1 if side == "over" else -1
        total = home_goals + away_goals
        return sum(weight * _leg(sign * (total - part), odds) for part, weight in split(line))
    raise ValueError("invalid market or side")

def expected_net(market, side, line, odds, score_probabilities):
    """Exact EV from a normalized score distribution, never from binary win probability."""
    _validate(line, odds)
    if not score_probabilities: raise ValueError("missing score distribution")
    mass = sum(score_probabilities.values())
    if abs(mass - 1) > 1e-6 or any(p < 0 or not isfinite(p) for p in score_probabilities.values()):
        raise ValueError("unnormalized score distribution")
    return sum(p * net_return(market, side, line, odds, h, a)
               for (h, a), p in score_probabilities.items())
