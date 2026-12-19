"""Research-only Poisson score distribution and settlement audit. No live feeds."""
from math import exp, factorial, fsum, isfinite

def poisson_scores(home_rate, away_rate, max_goals=12):
    if not all(type(x) in (float,int) and isfinite(x) and 0 <= x <= 8 for x in (home_rate,away_rate)):
        raise ValueError('invalid rates')
    if type(max_goals) is not int or not 5 <= max_goals <= 30:
        raise ValueError('invalid truncation')
    hp=[exp(-home_rate)*home_rate**i/factorial(i) for i in range(max_goals+1)]
    ap=[exp(-away_rate)*away_rate**i/factorial(i) for i in range(max_goals+1)]
    mass=fsum(hp)*fsum(ap)
    if mass <= 0: raise ValueError('zero mass')
    return [(h,a,hp[h]*ap[a]/mass) for h in range(max_goals+1) for a in range(max_goals+1)]

def audit_distribution(scores, current_score=(0,0), tol=1e-9):
    if not isinstance(scores,list) or not scores: return False
    seen=set(); weights=[]
    for row in scores:
        if not isinstance(row,(tuple,list)) or len(row)!=3: return False
        h,a,p=row
        if any(type(v) is not int or v<0 for v in (h,a)) or (h,a) in seen: return False
        if h<current_score[0] or a<current_score[1]: return False
        if type(p) not in (float,int) or not isfinite(p) or p<0 or p>1: return False
        seen.add((h,a));weights.append(p)
    return abs(fsum(weights)-1)<=tol
