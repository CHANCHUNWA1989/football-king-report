"""Chronology checks only; caller metadata is not authenticated."""
from dataclasses import dataclass
from datetime import datetime
from ops.wave24_model_contract import utc


@dataclass(frozen=True)
class TrainingResult:
    fixture_id: str
    kickoff: datetime
    finished: datetime
    observed: datetime
    ingested: datetime


def training_gate(rows, *, target_fixture_id, target_kickoff, cutoff, fitted):
    cutoff, fitted, kickoff = map(utc, (cutoff, fitted, target_kickoff))
    if not isinstance(target_fixture_id, str) or not target_fixture_id.strip():
        raise ValueError("invalid target")
    if not fitted <= cutoff < kickoff:
        raise ValueError("invalid fitting chronology")
    ids = set()
    for row in rows:
        if not isinstance(row, TrainingResult):
            raise ValueError("invalid training record")
        if not isinstance(row.fixture_id, str) or not row.fixture_id.strip():
            raise ValueError("invalid training identity")
        if row.fixture_id == target_fixture_id or row.fixture_id in ids:
            raise ValueError("target leakage or duplicate")
        start, end, observed, ingested = map(utc, (
            row.kickoff, row.finished, row.observed, row.ingested))
        if not start < end <= observed <= ingested <= fitted:
            raise ValueError("training result unavailable at fitting")
        ids.add(row.fixture_id)
    if not ids:
        raise ValueError("empty training set")
    return {"training_count": len(ids), "chronology_valid": True,
            "source_authenticated": False, "research_only": True,
            "status": "HOLD", "production_recommendations": "DISABLED"}
