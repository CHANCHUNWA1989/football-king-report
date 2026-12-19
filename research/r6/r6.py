"""Offline R6. Trusted caller supplies independently verified normalized evidence.
UTC epoch seconds. Home handicap or total, full final score including prior goals.
Never send raw snapshots to public logs. No production authorization.
"""
from math import fsum, isfinite


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def number(x):
    return type(x) in (int, float) and isfinite(x)


def grade(side, line, home, away):
    """Return -2..2 in half stakes. Away uses the inverse of the home line."""
    require(number(line) and abs(line) <= 100 and (4*line) % 1 == 0, 'line')
    require(side in ('home', 'away', 'over', 'under'), 'side')
    require(side in ('home', 'away') or line >= 0, 'total')
    margin = home-away+line if side in ('home', 'away') else home+away-line
    if side in ('away', 'under'):
        margin = -margin
    split = .25 if (4*line) % 2 else 0
    return sum((v > 0)-(v < 0) for v in (margin-split, margin+split))


def pair(values, low=0, high=100):
    a, b = values
    require(all(type(x) is int and low <= x <= high for x in (a,b)), 'pair')
    return a,b


def evaluate(f, q, model, now, ttl=30):
    result = dict(production_gate='HOLD', production_recommendations='DISABLED',
                  ev=None, probabilities=None)
    try:
        require(f['status']=='LIVE' and q['status']=='OPEN', 'closed')
        require(q['source']=='HKJC' and q['authorized'] is True and
                q['verified'] is True and q['basis']=='FULL_SCORE', 'source/basis')
        for row, fields in ((f, ('id','competition','home','away','source','revision')),
                            (q, ('market_id','evidence_id')), (model, ('version','report'))):
            for key in fields:
                require(isinstance(row[key], str) and row[key].strip(), key)
        require(f['home'] != f['away'], 'teams')
        for row in (q,model):
            for key in ('id','kickoff','revision','score','reds','minute'):
                require(row[key]==f[key] and type(row[key]) is type(f[key]), key)
        h,a = pair(f['score'])
        pair(f['reds'],0,11)
        require(type(f['minute']) is int and 0 <= f['minute'] <= 120, 'minute')
        k,s,t,c,p = f['kickoff'],f['observed'],q['quoted'],q['collected'],model['created']
        require(all(type(x) is int and x>0 for x in (now,k,s,t,c,p,ttl)), 'clock')
        require(k <= s <= t <= c <= now and s <= p <= now and now-s <= ttl
                and f['minute']*60 <= s-k+60 and s-k <= 10800, 'stale/time')
        require(model['calibrated'] is True and model['out_of_sample'] is True,
                'validation')
        sides = {'AH':('home','away'), 'OU':('over','under')}[q['market']]
        odds = q['odds']
        require(set(odds)==set(sides) and all(number(odds[x]) and
                1 < odds[x] <= 10000 for x in sides), 'prices')
        bins = [0.0]*5
        seen = set()
        for x,y,w in model['final_scores']:
            pair((x,y))
            require(x>=h and y>=a and (x,y) not in seen, 'score distribution')
            seen.add((x,y))
            require(number(w) and 0<=w<=1, 'weight')
            bins[grade(sides[0],q['line'],x,y)+2] += w
        require(abs(fsum(bins)-1)<1e-10, 'mass')
        probs = dict(zip(sides,(bins,bins[::-1])))
        ev = {side:(b[4]+b[3]/2)*(odds[side]-1)-b[0]-b[1]/2
              for side,b in probs.items()}
        result.update(probabilities=probs, ev=ev, reason='research only',
                      order=['loss','half_loss','push','half_win','win'],
                      evidence=q['evidence_id'], version=model['version'], as_of=now)
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        result['reason'] = str(exc)
    return result
