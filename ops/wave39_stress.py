"""Synthetic robustness diagnostics, not a release or betting signal."""
import math
from ops.wave38_ev import expected_return

def stress(models,odds):
    models=[tuple(p) for p in models]
    if len(models)<2: raise ValueError("two models required")
    for p in models: expected_return(p,odds)
    scenarios=[]
    for p in models:
        for epsilon in (0.,.025,.05,.10):
            q=[v*(1-epsilon) for v in p]
            q[0]+=epsilon
            for haircut in (0.,.025,.05,.10):
                price=1+(odds-1)*(1-haircut)
                scenarios.append(expected_return(q,price))
    disagreement=max(sum(abs(a-b) for a,b in zip(p,q))/2 for p in models for q in models)
    return {"scenario_count":len(scenarios),"min_ev":min(scenarios),"max_ev":max(scenarios),"model_total_variation":disagreement,"research_only":True,"production_gate":"HOLD","odds_verified":False}
