"""R9: strict offline join of sealed pregame predictions and independent final results.
No network, no executable odds, no promotion of production gate.
"""
from math import isfinite
from collections import Counter

def _timestamp(value):
    if type(value) is not int or value <= 0:
        raise ValueError("timestamp")
    return value

def _probabilities(values):
    if not isinstance(values,(list,tuple)) or len(values)!=3:
        raise ValueError("probabilities")
    if any(type(x) not in (int,float) or not isfinite(x) or x<0 or x>1 for x in values):
        raise ValueError("probabilities")
    if abs(sum(values)-1)>1e-9: raise ValueError("mass")
    return values

def pair_archives(predictions, results):
    """Return eligible R8 rows and auditable quarantine counts; no fuzzy matching."""
    if not isinstance(predictions,list) or not isinstance(results,list):
        raise ValueError("input")
    finals={}; ambiguous=set()
    for r in results:
        try:
            if r.get("independent_verified") is not True or r.get("status")!="FT":
                continue
            key=(r["match_id"],r["kickoff"])
            if not isinstance(key[0],str) or not key[0] or _timestamp(key[1])<=0:
                continue
            h,a=r["score"]
            if any(type(x) is not int or x<0 or x>100 for x in (h,a)):
                continue
            _timestamp(r["settled_at"])
            if r["settled_at"]<=r["kickoff"]:continue
            if key in finals and finals[key] != (h,a,r["settled_at"]):
                ambiguous.add(key)
            finals[key]=(h,a,r["settled_at"])
        except (KeyError,TypeError,ValueError):
            continue
    chosen={}; quarantined=Counter()
    for p in predictions:
        try:
            if p.get("sealed") is not True or p.get("production_recommendations")!="DISABLED":
                raise ValueError("unsealed")
            key=(p["match_id"],p["kickoff"])
            if not isinstance(key[0],str) or not key[0]:raise ValueError("id")
            _timestamp(key[1]);_timestamp(p["predicted_at"])
            if p["predicted_at"]>=p["kickoff"]:raise ValueError("future_prediction")
            _probabilities(p["probabilities"])
            if key in ambiguous:raise ValueError("conflicting_final")
            if key not in finals:raise ValueError("missing_independent_final")
            h,a,settled=finals[key]
            if p["predicted_at"]>=settled:raise ValueError("leakage")
            if key in chosen:raise ValueError("duplicate_prediction")
            chosen[key]=dict(match_id=key[0],predicted_at=p["predicted_at"],
                             kickoff=key[1],settled_at=settled,
                             p_home=p["probabilities"][0],p_draw=p["probabilities"][1],
                             p_away=p["probabilities"][2],
                             result="home" if h>a else "away" if a>h else "draw")
        except (KeyError,TypeError,ValueError) as e:
            quarantined[str(e)]+=1
    return dict(rows=sorted(chosen.values(),key=lambda x:(x["kickoff"],x["match_id"])),
                quarantine=dict(sorted(quarantined.items())),
                production_gate="HOLD",production_recommendations="DISABLED")
