"""Explicit league-scoped alias mapping; no fuzzy automatic acceptance."""
def normalize(s):
    if not isinstance(s,str) or not s.strip():
        raise ValueError("empty team")
    return " ".join(s.casefold().split())
def compile_aliases(records):
    out={}
    reverse={}
    for r in records:
        league=r["league"]
        a,b=normalize(r["source_name"]),normalize(r["target_name"])
        if r.get("reviewed") is not True or not r.get("evidence"):
            raise ValueError("unreviewed alias")
        k=(league,a)
        if k in out or (league,b) in reverse:
            raise ValueError("ambiguous alias")
        out[k]=b
        reverse[league,b]=a
    return out
def fixture_key(league,day,home,away,aliases):
    h,a=normalize(home),normalize(away)
    h,a=aliases.get((league,h),h),aliases.get((league,a),a)
    if h==a: raise ValueError("identity collision")
    return league,day,h,a
