"""Strict JSONL ingestion into the research-only manifest walk-forward gate.

Rejects non-JSON, missing fields, and duplicate fixture IDs. This is not
external evidence authentication and does not fetch any external URLs.
"""
import json
from pathlib import Path
from manifest_walk_forward import evaluate_manifest_walk_forward
from paired_evidence_manifest import validate_paired_evidence


def load_manifest_jsonl(path):
    rows = []
    for number, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        try:
            item = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid JSONL line {number}") from exc
        if not isinstance(item, dict):
            raise ValueError(f"non-object JSONL line {number}")
        rows.append(item)
    validate_paired_evidence(rows)
    return rows


def evaluate_manifest_jsonl(path, *, min_train=30, test_size=10, embargo_hours=24):
    return evaluate_manifest_walk_forward(
        load_manifest_jsonl(path), min_train=min_train,
        test_size=test_size, embargo_hours=embargo_hours)
