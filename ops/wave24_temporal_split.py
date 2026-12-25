"""Date-only research split; no verified result availability or production eligibility."""
import json
from datetime import date
from pathlib import Path
from ops.wave24_archive_audit import audit

def split(root):
    audit(root)
    groups = {k: [] for k in ("train", "validation", "test", "embargo")}
    for p in sorted(Path(root).glob("*/*.json")):
        for m in json.loads(p.read_bytes())["matches"]:
            ft = (m.get("score") or {}).get("ft")
            if ft is None:
                continue
            d = date.fromisoformat(m["date"])
            if d < date(2019, 7, 1):
                key = "train"
            elif d < date(2019, 7, 8):
                key = "embargo"
            elif d < date(2020, 9, 1):
                key = "validation"
            elif d < date(2020, 9, 8):
                key = "embargo"
            else:
                key = "test"
            groups[key].append((d.isoformat(), p.stem, m["team1"], m["team2"], *ft))
    for rows in groups.values():
        rows.sort()
    if not all(groups[k] for k in ("train", "validation", "test")):
        raise ValueError("empty partition")
    return groups

if __name__ == "__main__":
    groups = split("research/wave24_history")
    print(json.dumps({"counts": {k: len(v) for k,v in groups.items()},
                      "research_only": True, "availability_verified": False,
                      "production_gate": "HOLD"}, allow_nan=False))
