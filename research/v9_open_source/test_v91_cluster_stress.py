"""Deterministic cluster-aware synthetic stress tests for paired model rankings.

Clusters represent shared match environments; bootstrap samples clusters,
not individual fixtures. Synthetic evidence cannot certify performance.
"""
import math
import random
import unittest


def cluster_rank_stability(cluster_deltas, *, repetitions=2000, seed=91):
    if not isinstance(cluster_deltas, dict) or len(cluster_deltas) < 5:
        raise ValueError("at least five independent clusters required")
    clusters = []
    for key, values in cluster_deltas.items():
        if not isinstance(key, str) or not key or not isinstance(values, (list, tuple)) or not values:
            raise ValueError("invalid cluster")
        if any(type(x) not in (int, float) or not math.isfinite(x) for x in values):
            raise ValueError("invalid score delta")
        clusters.append(tuple(values))
    if type(repetitions) is not int or repetitions < 100:
        raise ValueError("at least 100 bootstrap repetitions required")
    rng = random.Random(seed)
    means = []
    for _ in range(repetitions):
        chosen = [clusters[rng.randrange(len(clusters))] for _ in clusters]
        total = sum(sum(group) for group in chosen)
        count = sum(len(group) for group in chosen)
        means.append(total/count)
    ordered = sorted(means)
    observed = sum(sum(c) for c in clusters)/sum(len(c) for c in clusters)
    return {"cluster_count": len(clusters), "fixture_count": sum(map(len, clusters)),
            "repetitions": repetitions, "observed_delta": observed,
            "bootstrap_p025": ordered[int(0.025*(repetitions-1))],
            "bootstrap_p975": ordered[int(0.975*(repetitions-1))],
            "challenger_better_fraction_synthetic": sum(x < 0 for x in means)/repetitions,
            "synthetic_only": True, "promotion_eligible": False,
            "production_gate": "HOLD/DISABLED"}


class ClusterStressTests(unittest.TestCase):
    def test_clustered_2000_repetitions(self):
        data = {f"season-{i}": [(-0.01 if i % 2 else 0.02)] * 20 for i in range(12)}
        a = cluster_rank_stability(data)
        self.assertEqual(a, cluster_rank_stability(data))
        self.assertEqual(a["fixture_count"], 240)
        self.assertFalse(a["promotion_eligible"])

    def test_cluster_rank_can_reverse(self):
        data = {f"season-{i}": [(-0.05 if i < 3 else 0.06)] * 15 for i in range(6)}
        result = cluster_rank_stability(data)
        self.assertLess(result["challenger_better_fraction_synthetic"], 1)

    def test_reject_nan(self):
        data = {f"c{i}": [0.1] for i in range(5)}
        data["c1"] = [float("nan")]
        with self.assertRaises(ValueError):
            cluster_rank_stability(data)


if __name__ == "__main__":
    unittest.main()
