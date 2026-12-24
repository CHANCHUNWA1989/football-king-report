"""V9.1 deterministic performance budget measurements, research-only.

Measured on synthetic evidence; report observations rather than arbitrary
pass/fail timing thresholds that vary with GitHub runner hardware.
"""
import json
import time
import tracemalloc
from datetime import datetime, timedelta, timezone
from paired_evidence_manifest import validate_paired_evidence


def measure_manifest_load(n=10000):
    if type(n) is not int or n < 1:
        raise ValueError("positive fixture count required")
    base = datetime(2025, 1, 1, tzinfo=timezone.utc)
    tracemalloc.start()
    total_started = time.monotonic()
    rows = []
    for i in range(n):
        kickoff = base + timedelta(minutes=i*30)
        rows.append({"fixture_id": f"synthetic-{i}", "kickoff_utc": kickoff.isoformat(),
                     "captured_utc": (kickoff-timedelta(hours=2)).isoformat(),
                     "baseline_version": "synthetic-p", "challenger_version": "synthetic-dc",
                     "baseline_probs": [0.4, 0.3, 0.3],
                     "challenger_probs": [0.45, 0.3, 0.25],
                     "result_available_utc": (kickoff+timedelta(hours=3)).isoformat(),
                     "result_source_a": "synthetic-a", "result_source_b": "synthetic-b",
                     "result_url_a": f"https://example.org/a/{i}",
                     "result_url_b": f"https://example.net/b/{i}",
                     "home_goals": i%4, "away_goals": i%3})
    build_seconds = time.monotonic() - total_started
    started = time.monotonic()
    try:
        result = validate_paired_evidence(rows)
        elapsed = time.monotonic() - started
        total_seconds = time.monotonic() - total_started
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return {"synthetic_fixture_count": n, "elapsed_seconds": round(elapsed, 4),
            "build_seconds": round(build_seconds, 4),
            "total_seconds": round(total_seconds, 4),
            "peak_traced_mib": round(peak/1048576, 3),
            "manifest_sha256": result["manifest_sha256"],
            "research_only": True, "production_gate": "HOLD/DISABLED"}


if __name__ == "__main__":
    small = measure_manifest_load(1000)
    large = measure_manifest_load(10000)
    ratio = large["elapsed_seconds"] / max(small["elapsed_seconds"], 1e-9)
    memory_ratio = large["peak_traced_mib"] / max(small["peak_traced_mib"], 1e-9)
    print(json.dumps({"baseline_1000": small, "load_10000": large,
                      "runtime_growth_ratio": round(ratio, 3),
                      "memory_growth_ratio": round(memory_ratio, 3),
                      "fixture_growth_ratio": 10,
                      "scaling_warning": ratio > 25,
                      "memory_scaling_warning": memory_ratio > 25,
                      "synthetic_only": True,
                      "production_gate": "HOLD/DISABLED"}, sort_keys=True))
