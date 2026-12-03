"""Leakage-resistant paired evaluation primitives for V9 research only.

Inputs are immutable pre-match probability snapshots with observed results.
No synthetic example may be reported as real predictive performance.
"""
import math
from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class Prediction:
    fixture_id: str
    kickoff_utc: datetime
    captured_utc: datetime
    probs: tuple[float, float, float]
    outcome: int  # 0=home, 1=draw, 2=away


def validate(p: Prediction) -> None:
    if p.kickoff_utc.tzinfo is None or p.captured_utc.tzinfo is None:
        raise ValueError("timezone-aware timestamps required")
    if p.captured_utc.astimezone(timezone.utc) >= p.kickoff_utc.astimezone(timezone.utc):
        raise ValueError("post-kickoff prediction rejected")
    if p.outcome not in (0, 1, 2):
        raise ValueError("invalid outcome")
    if len(p.probs) != 3 or any(not math.isfinite(v) or v < 0 or v > 1 for v in p.probs):
        raise ValueError("invalid probabilities")
    if abs(sum(p.probs) - 1.0) > 1e-8:
        raise ValueError("probabilities not normalized")


def scores(p: Prediction) -> dict[str, float]:
    validate(p)
    y = [float(i == p.outcome) for i in range(3)]
    log_loss = -math.log(max(p.probs[p.outcome], 1e-15))
    brier = sum((v - actual) ** 2 for v, actual in zip(p.probs, y))
    rps = sum((sum(p.probs[:k]) - sum(y[:k])) ** 2 for k in (1, 2)) / 2
    return {"log_loss": log_loss, "brier": brier, "rps": rps}


def paired_mean_ci(deltas: list[float], z: float = 1.96):
    """Approximate normal 95% CI for paired mean; requires at least 30 fixtures.

    Exploratory only: independent fixture-level differences are assumed.
    Correlated team/season clusters require a cluster-aware bootstrap.
    """
    if len(deltas) < 30:
        raise ValueError("at least 30 paired fixtures required for exploratory CI")
    if any(not math.isfinite(x) for x in deltas):
        raise ValueError("non-finite paired delta")
    mean = sum(deltas) / len(deltas)
    variance = sum((x - mean) ** 2 for x in deltas) / (len(deltas) - 1)
    half_width = z * math.sqrt(variance / len(deltas))
    return (mean - half_width, mean + half_width)


def compare_paired(baseline: list[Prediction], challenger: list[Prediction]):
    a, b = {p.fixture_id: p for p in baseline}, {p.fixture_id: p for p in challenger}
    if len(a) != len(baseline) or len(b) != len(challenger):
        raise ValueError("duplicate fixture IDs")
    if not a or a.keys() != b.keys():
        raise ValueError("non-identical fixture sets")
    differences = {metric: [] for metric in ("log_loss", "brier", "rps")}
    for fixture_id in sorted(a):
        old, new = a[fixture_id], b[fixture_id]
        if (old.kickoff_utc.astimezone(timezone.utc) != new.kickoff_utc.astimezone(timezone.utc)
                or old.outcome != new.outcome):
            raise ValueError("fixture outcome or kickoff mismatch")
        if old.captured_utc.astimezone(timezone.utc) != new.captured_utc.astimezone(timezone.utc):
            raise ValueError("paired prediction capture cutoff mismatch")
        old_scores, new_scores = scores(old), scores(new)
        for metric in differences:
            differences[metric].append(new_scores[metric] - old_scores[metric])
    return {"sample_size": len(a), "mean_delta_challenger_minus_baseline":
            {k: sum(v) / len(v) for k, v in differences.items()},
            "exploratory_normal_95pct_ci":
            {k: paired_mean_ci(v) for k, v in differences.items()} if len(a) >= 30 else None,
            "promotion_eligible": False,
            "research_only": True}
