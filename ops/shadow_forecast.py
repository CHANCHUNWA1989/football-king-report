"""Generate reproducible, **uncalibrated**, no-odds 1X2 shadow probabilities.

The only training inputs are finished results from prior local calendar days,
never future fixture scores. Outputs are research observations, not bets.
"""
import argparse
import hashlib
import json
import math
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from io import BytesIO
from urllib.request import urlopen
from zoneinfo import ZoneInfo

# Both forms are used in existing CI: "python ops/shadow_forecast.py" and
# "python -m ops.shadow_forecast". Keep the same league-scoped identity map.
if __package__:
    from .team_identity import team_id
    from .role_history_quality import build as role_history_quality
else:
    from team_identity import team_id
    from role_history_quality import build as role_history_quality

HK = ZoneInfo("Asia/Hong_Kong")
LEAGUES = ("epl", "championship", "bundesliga", "laliga", "seriea", "ligue1")
_DATETIME_TYPE = datetime



def _native_openliga_inputs(result, body, *, season, league):
    """Keep observed native IDs from the exact bytes normalized in this GET.

    This is field retention, not publisher authentication or a durable archive.
    The original gateway still selects/normalizes all research model inputs.
    """
    shortcuts = {"bundesliga": "bl1", "bundesliga2": "bl2", "bundesliga3": "bl3"}
    digest = hashlib.sha256(body).hexdigest()
    if (result.get("status") != "READY_RESEARCH" or result.get("source") != "OpenLigaDB"
            or result.get("league") != league or result.get("season") != season
            or result.get("sha256") != digest or league not in shortcuts):
        return result
    result["_same_response_source_sha256"] = digest
    def unique_object(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise ValueError("DUPLICATE_NATIVE_INPUT_KEY")
            value[key] = item
        return value

    def reject_nonfinite(value):
        raise ValueError("NONFINITE_NATIVE_INPUT")

    def finite_float(value):
        parsed = float(value)
        if not math.isfinite(parsed):
            raise ValueError("NONFINITE_NATIVE_INPUT")
        return parsed

    try:
        rows = json.loads(body, object_pairs_hook=unique_object,
                          parse_constant=reject_nonfinite, parse_float=finite_float)
    except (ValueError, UnicodeError, RecursionError):
        return result
    if not isinstance(rows, list) or len(rows) > 1300:
        return result

    def native_id(value):
        return type(value) is int and 0 < value <= 2**63 - 1

    scoped = [row for row in rows if isinstance(row, dict)
              and row.get("leagueShortcut") == shortcuts[league]
              and type(row.get("leagueSeason")) is int
              and row["leagueSeason"] == int(season[:4])]
    league_ids = {row["leagueId"] for row in scoped if native_id(row.get("leagueId"))}
    if len(league_ids) != 1:
        return result
    # Names only detect contradictions in the SAME response; never derive IDs.
    names_by_team, ids_by_name = defaultdict(set), defaultdict(set)
    for row in scoped:
        for role in ("team1", "team2"):
            team = row.get(role)
            if (isinstance(team, dict) and native_id(team.get("teamId"))
                    and isinstance(team.get("teamName"), str)):
                name = team["teamName"].strip()
                names_by_team[team["teamId"]].add(name)
                ids_by_name[name].add(team["teamId"])
    by_id = defaultdict(list)
    for row in rows:
        if isinstance(row, dict) and native_id(row.get("matchID")):
            by_id[row["matchID"]].append(row)
    for normalized in result.get("matches", []):
        if not isinstance(normalized, dict):
            continue
        event = normalized.get("event_id")
        if not isinstance(event, str) or not event.startswith("openligadb:"):
            continue
        suffix = event[len("openligadb:"):]
        if not suffix.isascii() or not suffix.isdecimal() or len(suffix) > 19:
            continue
        match_id = int(suffix)
        candidates = by_id.get(match_id, [])
        if event != "openligadb:" + str(match_id) or len(candidates) != 1:
            continue
        row = candidates[0]
        home, away = row.get("team1"), row.get("team2")
        if (type(row.get("leagueSeason")) is not int
                or row["leagueSeason"] != int(season[:4])
                or row.get("leagueShortcut") != shortcuts[league]
                or not native_id(row.get("leagueId"))
                or not isinstance(home, dict) or not isinstance(away, dict)
                or not native_id(home.get("teamId")) or not native_id(away.get("teamId"))
                or home["teamId"] == away["teamId"]
                or len(names_by_team[home["teamId"]]) != 1
                or len(names_by_team[away["teamId"]]) != 1
                or not isinstance(home.get("teamName"), str)
                or not isinstance(away.get("teamName"), str)
                or normalized.get("home") != home["teamName"].strip()
                or normalized.get("away") != away["teamName"].strip()
                or len(ids_by_name[home["teamName"].strip()]) != 1
                or len(ids_by_name[away["teamName"].strip()]) != 1):
            continue
        normalized["_same_response_native_fixture_input"] = {
            "schema": "football-king-native-fixture-input-observation-v1",
            "status": "UNAUTHENTICATED", "provider": "OpenLigaDB",
            "match_id": match_id, "home_team_id": home["teamId"],
            "away_team_id": away["teamId"], "league_id": row["leagueId"],
            "league_shortcut": row["leagueShortcut"], "league_season": row["leagueSeason"],
            "source_response_sha256": digest,
            "native_ids_from_same_response_as_gateway_fixture": True,
            "source_identity_authenticated": False, "source_capture_authenticated": False,
            "raw_input_durably_archived": False, "native_ids_used_as_model_features": False,
            "eligible_for_model_scoring": False,
        }
    return result


def _get_fixtures_with_native_inputs(*, season, league, clock=None):
    """Use the original one-GET gateway while retaining same-response metadata."""
    from fixture_gateway import get_fixtures, fetch_openligadb

    def observed_openliga(season, league, clock=None):
        captured = []

        def buffered_opener(request, timeout):
            # Preserve the gateway's URL, timeout, read bound and single request.
            # No new capture timestamp: its supplied clock may be entry-frozen.
            with urlopen(request, timeout=timeout) as response:
                body = response.read(8_000_001)
            captured.append(body)
            return BytesIO(body)

        result = fetch_openligadb(season, league, opener=buffered_opener, clock=clock)
        if len(captured) == 1:
            _native_openliga_inputs(result, captured[0], season=season, league=league)
        return result

    return get_fixtures(season=season, league=league, clock=clock,
                        openligadb_fn=observed_openliga)


def _valid_clock(value):
    if (not isinstance(value, _DATETIME_TYPE) or value.tzinfo is None
            or value.utcoffset() is None):
        raise ValueError("INVALID_GENERATION_CLOCK")
    return value


def _schedule_clock_window(audit, market, now):
    """Bound the time-dependent enrichment gates without repeating its work.

    All other enrichment gates are static while the HK calendar day is fixed.
    Include even unused observations: a boundary crossing may conservatively
    reject a league, but cannot silently keep an expired schedule input.
    """
    from schedule_enrichment import age_ok, utc
    if not isinstance(audit, dict):
        return None
    windows = []
    rows = audit.get("sampled_fixtures", [])
    if isinstance(rows, list):
        for row in rows[:150]:
            try:
                kickoff = utc(row["kickoff_utc"])
                windows.append(now+timedelta(minutes=60) <= kickoff <= now+timedelta(days=7))
            except (KeyError, ValueError, TypeError, OverflowError):
                windows.append(None)
    try:
        from schedule_enrichment import MAX_SOURCE_AGE
        free_age_ok=timedelta(0)<=now-utc(audit["collected_utc"])<=MAX_SOURCE_AGE
    except (KeyError,ValueError,TypeError,OverflowError):
        free_age_ok=False
    return (age_ok(audit.get("collected_utc"), now),
            age_ok(market.get("as_of_utc"), now) if isinstance(market, dict) else False,
            tuple(windows), free_age_ok)


def poisson_1x2(home_rate, away_rate):
    if not all(math.isfinite(x) and 0.1 <= x <= 5.5 for x in (home_rate, away_rate)):
        raise ValueError("MODEL_RATE_OUT_OF_RANGE")
    h = [math.exp(-home_rate) * home_rate**i / math.factorial(i) for i in range(12)]
    a = [math.exp(-away_rate) * away_rate**i / math.factorial(i) for i in range(12)]
    values = [0.0, 0.0, 0.0]
    for i, hi in enumerate(h):
        for j, aj in enumerate(a):
            values[0 if i > j else 1 if i == j else 2] += hi * aj
    total = sum(values)
    return [round(x / total, 7) for x in values]


def _utc(s):
    dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("NAIVE_KICKOFF")
    return dt.astimezone(timezone.utc)


def predict_league(rows, league, now):
    """Return only genuinely pre-kickoff fixtures, with training data prior to today."""
    today = now.astimezone(HK).date()
    history, scheduled = [], []
    seen = {}
    # Same league-scoped identity policy as market pairing. Two different
    # source IDs for the exact same clubs AND exact kickoff are ambiguous.
    # Keep different kickoff hypotheses separate: the completion-clock guard
    # needs to refilter them independently if a source revises schedule times.
    seen_canonical_fixtures = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        h, a = row.get("home"), row.get("away")
        if not all(isinstance(t, str) and t and len(t) < 110 for t in (h, a)) or h == a:
            continue
        # A team's alternate provider spelling is NOT another football club.
        # Never fuzzy-match beyond the curated, league-scoped alias table.
        home_identity, away_identity = team_id(league, h), team_id(league, a)
        if not home_identity or not away_identity or home_identity == away_identity:
            continue
        try:
            match_day = date.fromisoformat(row["date"])
        except (KeyError, ValueError, TypeError):
            continue
        score = row.get("score_ft")
        if (match_day < today and row.get("status") == "FINISHED"
                and isinstance(score, list) and len(score) == 2
                and all(type(x) is int and 0 <= x <= 20 for x in score)):
            history.append((match_day, h, a, score[0], score[1]))
        kickoff = row.get("kickoff_utc")
        if not kickoff or score is not None or row.get("status") != "SCHEDULED":
            continue
        try:
            dt = _utc(kickoff)
        except (ValueError, TypeError):
            continue
        if (dt.astimezone(HK).date() != match_day
                or not (now + timedelta(minutes=10) < dt)
                or match_day > today + timedelta(days=21)):
            continue
        event_id = str(row.get("event_id") or league + "|" + match_day.isoformat() + "|" + h + "|" + a)
        candidate = (dt, event_id, h, a, row.get("schedule_utc_source"))
        if event_id in seen:
            if seen[event_id][:4] != candidate[:4]:
                return []  # conflicting fixture identity or kickoff
            continue
        canonical_fixture = (match_day, home_identity, away_identity, dt)
        known_event_id = seen_canonical_fixtures.get(canonical_fixture)
        if known_event_id is not None and known_event_id != event_id:
            return []  # alias duplicate with same kickoff but different IDs
        seen_canonical_fixtures[canonical_fixture] = event_id
        seen[event_id] = candidate
        scheduled.append(candidate)
    # Never train on duplicated source rows or conflicting revisions of the same fixture.
    # A duplicated result must not artificially increase the training sample.
    unique_history = {}
    for item in history:
        key = (item[0], team_id(league, item[1]), team_id(league, item[2]))
        if key in unique_history:
            if unique_history[key][3:] != item[3:]:
                return []  # same clubs/day, conflicting FT result: fail closed
            # Stable hash regardless of which identical-score alias was first.
            unique_history[key] = min(item, unique_history[key])
        else:
            unique_history[key] = item
    history = list(unique_history.values())
    if len(history) < 30:
        return []
    team_appearances = defaultdict(int)
    home_for = defaultdict(list)
    away_for = defaultdict(list)
    for _, h, a, gh, ga in history:
        home_identity, away_identity = team_id(league, h), team_id(league, a)
        team_appearances[home_identity] += 1
        team_appearances[away_identity] += 1
        home_for[home_identity].append((gh, ga))
        away_for[away_identity].append((ga, gh))
    league_home = max(0.3, sum(r[3] for r in history) / len(history))
    league_away = max(0.3, sum(r[4] for r in history) / len(history))
    raw_history = json.dumps(sorted(history), ensure_ascii=False, default=str).encode("utf-8")
    digest = hashlib.sha256(raw_history).hexdigest()
    predictions = []
    prior = 6
    for ko, event_id, h, a, schedule_source in sorted(scheduled):
        home_identity, away_identity = team_id(league, h), team_id(league, a)
        if team_appearances[home_identity] < 3 or team_appearances[away_identity] < 3:
            continue
        def mean_role(team, group, i, average):
            values = group[team]
            return (sum(x[i] for x in values) + prior * average) / (len(values) + prior)
        h_attack = mean_role(home_identity, home_for, 0, league_home)
        a_defense = mean_role(away_identity, away_for, 1, league_home)
        a_attack = mean_role(away_identity, away_for, 0, league_away)
        h_defense = mean_role(home_identity, home_for, 1, league_away)
        expected_home = min(5.5, max(0.1, h_attack * a_defense / league_home))
        expected_away = min(5.5, max(0.1, a_attack * h_defense / league_away))
        probabilities = poisson_1x2(expected_home, expected_away)
        # The total team-appearance gate above does not guarantee that the
        # home team's HOME role or away team's AWAY role has enough matches.
        # Preserve the frozen probabilities and expose count-only metadata.
        role_coverage = role_history_quality(
            team_appearances[home_identity], team_appearances[away_identity],
            len(home_for[home_identity]), len(away_for[away_identity]))
        predictions.append({
            "league": league, "event_id": event_id, "home": h, "away": a,
            "kickoff_utc": ko.isoformat(), "prediction_utc": now.isoformat(),
            "model": "poisson-shrinkage-unvalidated-v4.1",
            "training_games": len(history), "training_cutoff_local_day": (today - timedelta(days=1)).isoformat(),
            "training_observations_sha256": digest,
            "p_home": probabilities[0], "p_draw": probabilities[1], "p_away": probabilities[2],
            "expected_home_goals": round(expected_home, 5),
            "expected_away_goals": round(expected_away, 5),
            "role_sample_quality": role_coverage,
            "training_identity_method": "league_scoped_curated_alias_or_exact_fold_v1",
            "schedule_utc_source": schedule_source or "original_fixture_gateway",
            "schedule_time_agreement_only_not_result_verification": bool(schedule_source),
            "calibrated": False, "verified_market_odds": False,
            "production_recommendations": "DISABLED",
        })
    return predictions


def generate(now=None, getter=None, *, return_finished=False,
             secondary_snapshot=None, market_schedule=None, return_source_evidence=False):
    # Explicit now is the unchanged, fixed offline/replay cutoff. Live runs
    # anchor training to the entry HK day, then stamp only after computation.
    live = now is None
    now = _valid_clock(datetime.now(timezone.utc) if live else now)
    if live:
        now = now.astimezone(timezone.utc)
    last_clock, clock_problem = now, None

    def source_clock():
        nonlocal last_clock, clock_problem
        if not live:
            return now
        try:
            sampled = _valid_clock(datetime.now(timezone.utc)).astimezone(timezone.utc)
        except (ValueError, TypeError, OverflowError):
            clock_problem = clock_problem or "GENERATION_CLOCK_UNAVAILABLE"
            return last_clock
        if sampled < last_clock:
            clock_problem = clock_problem or "GENERATION_CLOCK_REWOUND"
        if sampled.astimezone(HK).date() != now.astimezone(HK).date():
            clock_problem = clock_problem or "GENERATION_HK_CALENDAR_DAY_CHANGED"
        last_clock = sampled
        return sampled
    # Explicit replay getters cannot inject same-response provenance claims.
    native_input_getter = getter is None
    # Pure unit tests may supply a fake source without the separately unpacked V4.1 app.
    if getter is None:
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
        getter = _get_fixtures_with_native_inputs
    local = now.astimezone(HK)
    start_year = local.year if local.month >= 7 else local.year - 1
    season = f"{start_year}-{(start_year+1)%100:02d}"
    predictions, sources = [], []
    enrichment_total = 0
    agreement_total = 0
    finished_observations = []
    enrichment_inputs = {}
    source_batches = []
    for league in LEAGUES:
        try:
            raw = getter(season=season, league=league, clock=source_clock)
            if live:
                source_clock()  # A getter need not invoke its injected clock.
            data = raw.get("matches", [])
            if raw.get("status") != "READY_RESEARCH" or not isinstance(data, list):
                raise ValueError("NO_PUBLIC_SEASON_RESULTS")
            if return_source_evidence:
                try:
                    from .fixture_source_evidence import capture_batch
                except ImportError:
                    from fixture_source_evidence import capture_batch
                source_batches.append(capture_batch(league, season, raw, source_clock(),
                                                    replay=not (live and native_input_getter)))
            enrichment = {}
            if secondary_snapshot is not None:
                from schedule_enrichment import enrich
                original_data = data
                data, enrichment = enrich(data, league, secondary_snapshot, market_schedule, now)
                if live:
                    enrichment_inputs[league] = (original_data, data)
                enrichment_total += (
                    enrichment["updated_existing_schedules"]
                    + enrichment["added_crosschecked_schedules"]
                )
                agreement_total += enrichment["source_time_agreements"]
            preds = predict_league(data, league, now)
            if native_input_getter:
                native_inputs = {row.get("event_id"): row["_same_response_native_fixture_input"]
                                 for row in data if isinstance(row, dict)
                                 and "_same_response_native_fixture_input" in row}
                for prediction in preds:
                    evidence = native_inputs.get(prediction["event_id"])
                    if evidence is not None:
                        prediction["native_fixture_input"] = dict(evidence)
            predictions.extend(preds)
            if return_finished:
                for event in data:
                    if not isinstance(event,dict) or event.get("status")!="FINISHED":
                        continue
                    score=event.get("score_ft")
                    if (not isinstance(score,list) or len(score)!=2
                            or not all(type(x) is int and 0<=x<=20 for x in score)):
                        continue
                    home,away=event.get("home"),event.get("away")
                    if not all(isinstance(t,str) and t for t in (home,away)):
                        continue
                    finished_observations.append({
                        "league":league,"home":home,"away":away,
                        "date":event.get("date"),
                        "kickoff_utc":event.get("kickoff_utc"),
                        "score_ft":score,"status":"FINISHED",
                        "source":raw.get("source"),
                        "source_url":raw.get("source_url"),
                    })
            sources.append({
                "league": league, "source": raw.get("source"), "source_url": raw.get("source_url"),
                "status": "READY_RESEARCH", "training_and_candidate_source_unverified": True,
                "predictions": len(preds), "season": season,
                "secondary_schedule_utc_enriched": (
                    enrichment.get("updated_existing_schedules", 0)
                    + enrichment.get("added_crosschecked_schedules", 0)
                ),
                "two_source_confirmed_schedule_restorations": enrichment.get(
                    "added_crosschecked_schedules", 0),
                "secondary_market_fixture_utc_agreements": enrichment.get("source_time_agreements", 0),
                "secondary_only_fixture_utc_agreements": enrichment.get("free_publisher_time_agreements", 0),
                "secondary_schedule_audit": {
                    key: enrichment.get(key, 0) for key in (
                        "secondary_scheduled", "gateway_scheduled_fixture_keys",
                        "unmatched_gateway_fixture_keys",
                        "unmatched_market_fixture_keys",
                        "calendar_date_conflicts",
                        "free_gateway_unconfirmed_rows",
                        "free_exact_two_publisher_pairs",
                        "free_gateway_missing_or_ambiguous",
                        "free_gateway_conflict","free_unconfirmed_promoted")
                },
                **({"source_response_sha256": raw["_same_response_source_sha256"]}
                   if native_input_getter and "_same_response_source_sha256" in raw else {}),
                "captured_utc": raw.get("captured_utc"),
                "upstream_updated_utc": raw.get("upstream_updated_utc"),
            })
        except (ValueError, TypeError, OSError, OverflowError, KeyError) as exc:
            sources.append({"league": league, "status": "HOLD", "reason": type(exc).__name__,
                            "predictions": 0})
    context_checked_at = source_clock() if live else now
    completion_exclusions = 0
    changed_enrichment = []
    if live and clock_problem is None:
        # Run the expensive context replay before the final clock. Do not let
        # time spent validating the input backdate the resulting prediction.
        for league, (original_data, used_data) in enrichment_inputs.items():
            checked, _ = enrich(original_data, league, secondary_snapshot, market_schedule, context_checked_at)
            if checked != used_data:
                changed_enrichment.append(league)
    completed = source_clock() if live else now
    if live:
        if clock_problem is not None:
            completion_exclusions = len(predictions)
            predictions, finished_observations = [], []
            enrichment_total = agreement_total = 0
        else:
            # A bounded temporal signature catches age/window boundaries
            # crossed during that replay, without another full replay loop.
            if enrichment_inputs and (_schedule_clock_window(secondary_snapshot, market_schedule, context_checked_at)
                                      != _schedule_clock_window(secondary_snapshot, market_schedule, completed)):
                changed_enrichment = list(enrichment_inputs)
            retained = []
            for row in predictions:
                if (row["league"] in changed_enrichment
                        or (_utc(row["kickoff_utc"])-completed).total_seconds() <= 600):
                    completion_exclusions += 1
                    continue
                row["prediction_utc"] = completed.isoformat()
                retained.append(row)
            predictions = retained
        counts = defaultdict(int)
        for row in predictions:
            counts[row["league"]] += 1
        for source in sources:
            source["predictions"] = counts[source["league"]]
            if clock_problem is not None or source["league"] in changed_enrichment:
                source["status"] = "HOLD"
                source["reason"] = clock_problem or "ENRICHMENT_CONTEXT_CHANGED_AT_COMPLETION"
    predictions.sort(key=lambda row: (row["kickoff_utc"], row["league"], row["event_id"]))
    output = {
        "schema": "football-king-uncalibrated-shadow-1",
        "as_of_utc": completed.isoformat(), "season": season,
        "status": "SHADOW_ONLY" if predictions else "HOLD",
        "predictions_count": len(predictions), "sources": sources,
        "predictions": predictions,
        "additional_precise_schedule_utc": enrichment_total,
        "independent_schedule_market_time_agreements": agreement_total,
        "secondary_schedule_sources_only_not_model_odds": True,
        "lineups_confirmed": False, "xg_verified": False,
        "market_odds_available": False, "model_calibrated": False,
        "independently_verified_results": False,
        "production_recommendations": "DISABLED",
        "warning": "Model output is uncalibrated research, not betting recommendations or proof of profitability.",
    }
    if live:
        output["generation_clock"] = {
            "mode": "ACTUAL_BATCH_COMPUTATION_COMPLETION_UTC",
            "started_utc": now.isoformat(), "completed_utc": completed.isoformat(),
            "sampled_clock_order_and_hk_day_valid": clock_problem is None,
            "reason": clock_problem, "excluded_predictions": completion_exclusions,
            "enrichment_context_changed_leagues": changed_enrichment,
            "source_capture_or_actual_kickoff_authenticated": False,
        }
    if return_source_evidence:
        try:
            from .fixture_source_evidence import assemble
        except ImportError:
            from fixture_source_evidence import assemble
        output["_internal_source_evidence"] = assemble(source_batches, completed,
                                                         clock_problem=clock_problem)
    if return_finished:
        output["_internal_finished_results"] = {
            "schema":"football-king-single-source-finished-results-1",
            "captured_utc":completed.isoformat(),
            "records":finished_observations,
            "independently_verified_all_leagues":False,
            "production_recommendations":"DISABLED",
        }
    return output


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output", required=True)
    p.add_argument("--finished-output", default=None)
    p.add_argument("--source-evidence-output", default=None)
    p.add_argument("--secondary", default="sources/latest.json")
    p.add_argument("--market-schedule", default="market/latest.json")
    args = p.parse_args()
    def safe_read(path):
        try:
            obj = json.loads(Path(path).read_text(encoding="utf-8"))
            return obj if isinstance(obj, dict) else None
        except (OSError, UnicodeError, ValueError):
            return None
    result = generate(return_finished=bool(args.finished_output),
                      return_source_evidence=bool(args.source_evidence_output),
                      secondary_snapshot=safe_read(args.secondary),
                      market_schedule=safe_read(args.market_schedule) or {})
    internal = result.pop("_internal_finished_results", None)
    evidence = result.pop("_internal_source_evidence", None)
    if args.source_evidence_output:
        location = Path(args.source_evidence_output)
        location.parent.mkdir(parents=True, exist_ok=True)
        location.write_text(json.dumps(evidence, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    if args.finished_output:
        location = Path(args.finished_output)
        location.parent.mkdir(parents=True,exist_ok=True)
        location.write_text(json.dumps(internal,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "predictions": result["predictions_count"],
                      "source_results": result["sources"],
                      "production_recommendations": "DISABLED"}, ensure_ascii=False))
