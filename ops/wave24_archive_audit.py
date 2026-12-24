"""Offline structural audit; not independent result authentication."""
import json
import hashlib
from pathlib import Path
from datetime import date

def audit(root):
    seen = set()
    files = []
    missing = 0
    for p in sorted(Path(root).glob("*/*.json")):
        raw = p.read_bytes()
        if len(raw) > 16 * 1024 * 1024:
            raise ValueError("oversized archive")
        start, end = p.parent.name.split("-")
        year = int(start)
        if int(end) != (year + 1) % 100:
            raise ValueError("invalid season")
        matches = json.loads(raw)["matches"]
        count = 0
        for m in matches:
            ft = (m.get("score") or {}).get("ft")
            if ft is None:
                missing += 1
                continue
            d = date.fromisoformat(m["date"])
            if not date(year, 7, 1) <= d <= date(year + 1, 10, 31):
                raise ValueError("date outside season window")
            teams = tuple(" ".join(m[k].split()).casefold() for k in ("team1", "team2"))
            if not all(teams) or teams[0] == teams[1]:
                raise ValueError("invalid teams")
            if not isinstance(ft, list) or len(ft) != 2 or any(type(x) is not int or not 0 <= x <= 99 for x in ft):
                raise ValueError("invalid score")
            key = (p.stem, d.isoformat(), *teams)
            if key in seen:
                raise ValueError("duplicate fixture")
            seen.add(key)
            count += 1
        files.append({"file": str(p.relative_to(root)), "sha256": hashlib.sha256(raw).hexdigest(), "complete": count})
    if not files:
        raise ValueError("empty archive")
    return {"files": files, "complete": len(seen), "missing_score": missing,
            "source_authenticated": False, "research_only": True, "production_gate": "HOLD"}

if __name__ == "__main__":
    print(json.dumps(audit("research/wave24_history"), allow_nan=False, indent=2))
