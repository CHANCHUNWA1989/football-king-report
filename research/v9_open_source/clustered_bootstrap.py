"""Cluster-aware paired bootstrap for research-only football model comparisons.

Resample clusters (e.g. league-season) instead of fixtures to avoid treating
correlated matches as independent. No promotion decision is made here.
"""
import math
import random


def clustered_paired_bootstrap(deltas_by_cluster, *, repetitions=2000, seed=20261130):
    if not isinstance(deltas_by_cluster, dict) or len(deltas_by_cluster) < 5:
        raise ValueError("at least five independent clusters required")
    if not isinstance(repetitions, int) or repetitions < 200:
        raise ValueError("at least 200 bootstrap repetitions required")
    clusters = []
    for key in sorted(deltas_by_cluster):
        values = deltas_by_cluster[key]
        if not values or any(not isinstance(x, (int, float)) or not math.isfinite(x) for x in values):
            raise ValueError("each cluster must have finite paired deltas")
        clusters.append(tuple(values))
    count = sum(map(len, clusters))
    if count < 30:
        raise ValueError("at least 30 paired fixtures required")
    mean = sum(sum(c) for c in clusters) / count
    rng = random.Random(seed)
    draws = []
    for _ in range(repetitions):
        sampled = [clusters[rng.randrange(len(clusters))] for _ in clusters]
        draws.append(sum(sum(c) for c in sampled) / sum(len(c) for c in sampled))
    draws.sort()
    low = draws[int(.025 * (repetitions - 1))]
    high = draws[int(.975 * (repetitions - 1))]
    return {
        "sample_size": count,
        "cluster_count": len(clusters),
        "mean_delta_challenger_minus_baseline": mean,
        "cluster_bootstrap_95pct_ci": [low, high],
        "bootstrap_repetitions": repetitions,
        "seed": seed,
        "research_only": True,
        "promotion_eligible": False,
    }
