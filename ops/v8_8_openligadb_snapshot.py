"""Offline OpenLigaDB full-time snapshot normalization; single-source research evidence only."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

def normalize(raw, collected_utc):
    if type(raw) is not bytes or len(raw) > 2 * 1024 * 1024:
        raise ValueError("INVALID_SNAPSHOT_SIZE")
    clock = datetime.fromisoformat(collected_utc.replace("Z", "+00:00"))
    if clock.utcoffset() is None or clock.utcoffset().total_seconds() != 0:
        raise ValueError("COLLECTION_TIME_NOT_UTC")
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict) or type(data.get("matchID")) is not int:
        raise ValueError("INVALID_MATCH")
    kickoff_claim = data.get("matchDateTimeUTC")
    if kickoff_claim is not None:
        if not isinstance(kickoff_claim, str):
            raise ValueError("INVALID_KICKOFF_TIME")
        try:
            kickoff = datetime.fromisoformat(kickoff_claim.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("INVALID_KICKOFF_TIME") from exc
        if kickoff.utcoffset() is None or kickoff.utcoffset().total_seconds() != 0:
            raise ValueError("INVALID_KICKOFF_TIME")
        if clock < kickoff:
            raise ValueError("COLLECTION_BEFORE_KICKOFF")
    match_id = data["matchID"]
    if match_id <= 0 or data.get("matchIsFinished") is not True:
        raise ValueError("NOT_FINISHED")
    results = data.get("matchResults")
    if not isinstance(results, list):
        raise ValueError("NO_RESULTS")
    # OpenLigaDB resultTypeID=2 denotes final score in standard Bundesliga feeds;
    # refuse ambiguity rather than selecting a first or last score.
    final = [r for r in results if isinstance(r, dict) and r.get("resultTypeID") == 2]
    if len(final) != 1:
        raise ValueError("AMBIGUOUS_FULL_TIME_RESULT")
    result = final[0]
    home, away = result.get("pointsTeam1"), result.get("pointsTeam2")
    if not all(type(v) is int and 0 <= v <= 50 for v in (home, away)):
        raise ValueError("INVALID_SCORE")
    team1, team2 = data.get("team1"), data.get("team2")
    if not all(isinstance(t, dict) and type(t.get("teamId")) is int and isinstance(t.get("teamName"), str) and t["teamName"].strip() for t in (team1, team2)):
        raise ValueError("INVALID_TEAMS")
    if team1["teamId"] == team2["teamId"]:
        raise ValueError("SAME_TEAM")
    return {"schema": "football-king-v8-8-single-source-result-v1",
            "status": "HOLD", "production_recommendations": "DISABLED",
            "independently_verified": False, "authenticated_samples": 0,
            "source": "openligadb", "source_url": "https://api.openligadb.de/getmatchdata/" + str(match_id),
            "source_sha256": hashlib.sha256(raw).hexdigest(),
            "collected_utc": clock.isoformat(), "match_id": match_id,
            "league_shortcut": data.get("leagueShortcut"),
            "kickoff_utc_claim": data.get("matchDateTimeUTC"),
            "home_team_id": team1["teamId"], "home": team1["teamName"],
            "away_team_id": team2["teamId"], "away": team2["teamName"],
            "full_time_score": [home, away]}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--snapshot", required=True)
    p.add_argument("--collected-utc", required=True)
    p.add_argument("--output", required=True)
    a = p.parse_args()
    path = Path(a.snapshot)
    if path.stat().st_size > 2 * 1024 * 1024:
        raise ValueError("INVALID_SNAPSHOT_SIZE")
    report = normalize(path.read_bytes(), a.collected_utc)
    Path(a.output).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()
