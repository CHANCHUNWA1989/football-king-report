"""Fail-closed JSONL intake for paired V9 research evaluations.

Input schema: fixture_id, kickoff_utc, captured_utc, outcome,
probs=[home,draw,away], model_version, source_id, evidence_url.
The same fixture must have an independently supplied prediction per model.
"""
import json
from datetime import datetime
from pathlib import Path
from paired_evaluation import Prediction, compare_paired


def parse_timestamp(value):
    if not isinstance(value, str):
        raise ValueError("timestamp must be ISO8601 string")
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def load_snapshots(path, *, expected_model):
    predictions = []
    for line_number, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        try:
            item = json.loads(raw)
            required = ("fixture_id", "kickoff_utc", "captured_utc", "outcome",
                        "probs", "model_version", "source_id", "evidence_url")
            if any(k not in item for k in required):
                raise ValueError("missing required evidence fields")
            if item["model_version"] != expected_model:
                raise ValueError("model version mismatch")
            if not isinstance(item["source_id"], str) or not item["source_id"].strip():
                raise ValueError("source ID required")
            if not isinstance(item["evidence_url"], str) or not item["evidence_url"].startswith("https://"):
                raise ValueError("https evidence URL required")
            if not isinstance(item["fixture_id"], str) or not item["fixture_id"].strip():
                raise ValueError("fixture ID required")
            p = Prediction(item["fixture_id"], parse_timestamp(item["kickoff_utc"]),
                           parse_timestamp(item["captured_utc"]), tuple(item["probs"]),
                           item["outcome"])
            from paired_evaluation import validate
            validate(p)
            predictions.append(p)
        except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
            raise ValueError(f"invalid evidence line {line_number}: {exc}") from exc
    if not predictions:
        raise ValueError("empty evidence file")
    return predictions


def evaluate_files(baseline_path, challenger_path, *, baseline_model, challenger_model):
    if baseline_model == challenger_model:
        raise ValueError("distinct model versions required")
    return compare_paired(
        load_snapshots(baseline_path, expected_model=baseline_model),
        load_snapshots(challenger_path, expected_model=challenger_model),
    )
