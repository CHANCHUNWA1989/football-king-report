"""Research-only probability calibration; never enables production."""
import math

def poisson_over25(mu):
    if not math.isfinite(mu) or mu < 0:
        raise ValueError("invalid expected goals")
    return 1-math.exp(-mu)*(1+mu+mu*mu/2)

def research_ev(p, odds, *, verified=False, calibrated=False):
    if not (math.isfinite(p) and 0<=p<=1 and math.isfinite(odds) and odds>1):
        raise ValueError("invalid probability or odds")
    return {"theoretical_ev":p*odds-1,"evidence_ready":bool(verified and calibrated),"production_gate":"HOLD"}

def fit_temperature(rows):
    """Fit on chronological calibration split only; rows=(probability,label)."""
    rows=list(rows)
    if len(rows)<100 or any(not 0<p<1 or y not in (0,1) for p,y in rows):
        raise ValueError("insufficient or invalid calibration data")
    def loss(t):
        return sum(max(z,0)-y*z+math.log1p(math.exp(-abs(z))) for p,y in rows for z in [math.log(p/(1-p))/t])/len(rows)
    return min((i/20 for i in range(5,101)),key=loss)
