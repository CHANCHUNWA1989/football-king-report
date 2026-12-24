"""Offline historical intake. Imported results are not verified availability evidence."""
import csv
import hashlib
import io
from datetime import date, datetime

MAX_BYTES = 16 * 1024 * 1024
MAX_ROWS = 100000


def parse_day(value, date_format):
    if date_format == "iso":
        return date.fromisoformat(value)
    if date_format == "dmy4":
        return datetime.strptime(value, "%d/%m/%Y").date()
    if date_format == "dmy2":
        return datetime.strptime(value, "%d/%m/%y").date()
    raise ValueError("unsupported date format")


def intake(raw, *, source, league, season, date_format="iso"):
    if not isinstance(raw, bytes) or not raw or len(raw) > MAX_BYTES:
        raise ValueError("invalid input size")
    if any(not isinstance(x, str) or not x.strip() for x in (source, league, season)):
        raise ValueError("missing provenance")
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
    required = {"Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"}
    if not reader.fieldnames or not required.issubset(reader.fieldnames) or len(set(reader.fieldnames)) != len(reader.fieldnames):
        raise ValueError("invalid CSV header")
    rows = []
    seen = set()
    for row in reader:
        if len(rows) >= MAX_ROWS:
            raise ValueError("row limit")
        if None in row or any(row[k] is None for k in required):
            raise ValueError("malformed row")
        day = parse_day(row["Date"], date_format)
        home, away = row["HomeTeam"].strip(), row["AwayTeam"].strip()
        if not home or not away or home.casefold() == away.casefold():
            raise ValueError("invalid teams")
        goals = tuple(int(row[k]) for k in ("FTHG", "FTAG"))
        if any(not 0 <= x <= 99 for x in goals):
            raise ValueError("invalid score")
        key = (day.isoformat(), home.casefold(), away.casefold())
        if key in seen:
            raise ValueError("duplicate fixture")
        seen.add(key)
        rows.append({"date": day.isoformat(), "home": home, "away": away,
                     "home_goals": goals[0], "away_goals": goals[1]})
    if not rows:
        raise ValueError("empty dataset")
    return {"source": source, "league": league, "season": season,
            "date_format": date_format, "sha256": hashlib.sha256(raw).hexdigest(), "count": len(rows),
            "rows": rows, "source_authenticated": False,
            "availability_verified": False, "research_only": True,
            "promotion_eligible": False, "status": "HOLD"}
