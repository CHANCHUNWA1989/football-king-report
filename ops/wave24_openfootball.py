"""Offline adapter for https://github.com/openfootball/football.json (CC0).
No network access or independently verified result availability.
"""
import csv
import io
import json
import hashlib
from ops.wave24_history_intake import intake, MAX_BYTES, MAX_ROWS


def import_openfootball(raw, *, league, season):
    if not isinstance(raw, bytes) or not raw or len(raw) > MAX_BYTES:
        raise ValueError("invalid input size")
    obj = json.loads(raw)
    if not isinstance(obj, dict) or not isinstance(obj.get("matches"), list):
        raise ValueError("invalid match collection")
    if len(obj["matches"]) > MAX_ROWS:
        raise ValueError("row limit")
    out = io.StringIO(newline="")
    writer = csv.writer(out)
    writer.writerow(["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"])
    skipped = 0
    for match in obj["matches"]:
        if not isinstance(match, dict):
            raise ValueError("invalid match")
        score = match.get("score")
        if score is None or isinstance(score, dict) and "ft" not in score:
            skipped += 1
            continue
        if not isinstance(score, dict):
            raise ValueError("invalid score")
        ft = score["ft"]
        if not isinstance(ft, list) or len(ft) != 2 or any(type(x) is not int or not 0 <= x <= 99 for x in ft):
            raise ValueError("invalid full-time score")
        fields = [match.get(k) for k in ("date", "team1", "team2")]
        if any(not isinstance(x, str) or not x.strip() for x in fields):
            raise ValueError("missing match fields")
        writer.writerow(fields + ft)
    result = intake(out.getvalue().encode("utf-8"), source="openfootball/football.json",
                    league=league, season=season)
    result["original_sha256"] = hashlib.sha256(raw).hexdigest()
    result["skipped_without_ft"] = skipped
    result["declared_license"] = "CC0-1.0"
    return result
