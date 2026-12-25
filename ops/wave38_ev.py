"""Research-only expectation arithmetic; no market recommendation."""
import math

def expected_return(probabilities, decimal_odds):
    p=tuple(probabilities)
    if len(p)!=5 or any(type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=1 for v in p) or abs(sum(p)-1)>1e-9:
        raise ValueError("invalid settlement probabilities")
    if type(decimal_odds) not in (int,float) or not math.isfinite(decimal_odds) or decimal_odds<=1:
        raise ValueError("invalid decimal odds")
    # Order: full loss, half loss, push, half win, full win.
    return math.fsum(v*r for v,r in zip(p,(-1,-.5,0,(decimal_odds-1)/2,decimal_odds-1)))

def research_report(probabilities,decimal_odds):
    return {"expected_return":expected_return(probabilities,decimal_odds),"odds_verified":False,"production_gate":"HOLD","research_only":True}
