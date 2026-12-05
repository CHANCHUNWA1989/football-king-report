"""Offline research-only scoring of independently supplied paired fixture records.

Scores are descriptive only. No records are automatically certified, and no
production gate can be promoted by this module.
"""
from math import log, isfinite


def score_paired_1x2(records):
    records = list(records)
    if not records:
        raise ValueError("empty paired evaluation")
    ids = set()
    totals = {"baseline": {"log_loss": 0.0, "brier": 0.0},
              "challenger": {"log_loss": 0.0, "brier": 0.0}}
    for row in records:
        if not isinstance(row, dict) or any(k not in row for k in
                ("fixture_id", "home_goals", "away_goals", "baseline_probs", "challenger_probs")):
            raise ValueError("incomplete paired evaluation")
        fid = row["fixture_id"]
        if not isinstance(fid, str) or not fid.strip() or fid in ids:
            raise ValueError("duplicate or invalid fixture")
        ids.add(fid)
        goals = (row["home_goals"], row["away_goals"])
        if any(type(v) is not int or v < 0 for v in goals):
            raise ValueError("invalid final score")
        outcome = 0 if goals[0] > goals[1] else 1 if goals[0] == goals[1] else 2
        for model, key in (("baseline", "baseline_probs"), ("challenger", "challenger_probs")):
            probs = row[key]
            if not isinstance(probs, (tuple, list)) or len(probs) != 3 or any(
                type(v) not in (int, float) or not isfinite(v) or v < 0 or v > 1 for v in probs
            ) or abs(sum(probs) - 1.0) > 1e-8:
                raise ValueError("invalid probability vector")
            # A zero probability for the observed outcome yields infinite log loss;
            # fail closed rather than silently omit the fixture.
            if probs[outcome] <= 0:
                raise ValueError("zero probability assigned to observed outcome")
            totals[model]["log_loss"] += -log(probs[outcome])
            totals[model]["brier"] += sum((p - (1 if i == outcome else 0)) ** 2
                                          for i, p in enumerate(probs))
    count = len(ids)
    return {
        "fixture_count": count,
        "baseline_log_loss": totals["baseline"]["log_loss"] / count,
        "challenger_log_loss": totals["challenger"]["log_loss"] / count,
        "baseline_brier": totals["baseline"]["brier"] / count,
        "challenger_brier": totals["challenger"]["brier"] / count,
        "delta_log_loss_challenger_minus_baseline":
            (totals["challenger"]["log_loss"] - totals["baseline"]["log_loss"]) / count,
        "delta_brier_challenger_minus_baseline":
            (totals["challenger"]["brier"] - totals["baseline"]["brier"]) / count,
        "external_sources_authenticated": False,
        "certified_oos_sample_increment": 0,
        "research_only": True,
        "promotion_eligible": False,
        "production_gate": "HOLD/DISABLED",
    }
