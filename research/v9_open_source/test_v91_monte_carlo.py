"""Deterministic synthetic Monte Carlo stability checks for V9.1.

All simulated outcomes are synthetic and cannot establish real performance.
"""
import math
import random
import statistics
import unittest


def monte_carlo_paired(*, repetitions=2000, fixtures=200, seed=20261130,
                       baseline=(0.42, 0.28, 0.30),
                       challenger=(0.44, 0.27, 0.29)):
    if type(repetitions) is not int or type(fixtures) is not int or repetitions < 100 or fixtures < 30:
        raise ValueError("insufficient simulation size")
    for p in (baseline, challenger):
        if len(p) != 3 or any(type(x) not in (int, float) or not math.isfinite(x) or x <= 0 or x >= 1 for x in p) or abs(sum(p)-1) > 1e-8:
            raise ValueError("invalid probability vector")
    rng = random.Random(seed)
    diffs = []
    wins = 0
    for _ in range(repetitions):
        delta = 0.0
        for _ in range(fixtures):
            x = rng.random()
            outcome = 0 if x < baseline[0] else (1 if x < baseline[0] + baseline[1] else 2)
            delta += math.log(baseline[outcome] / challenger[outcome])
        delta /= fixtures
        diffs.append(delta)
        if delta < 0:
            wins += 1
    ordered = sorted(diffs)
    return {"repetitions": repetitions, "fixtures_per_repetition": fixtures,
            "mean_log_loss_delta": statistics.mean(diffs),
            "p025": ordered[int(0.025*(repetitions-1))],
            "p975": ordered[int(0.975*(repetitions-1))],
            "challenger_better_fraction_synthetic": wins/repetitions,
            "synthetic_only": True, "promotion_eligible": False,
            "production_gate": "HOLD/DISABLED"}


class MonteCarloStressTests(unittest.TestCase):
    def test_two_thousand_repetitions_deterministic(self):
        a = monte_carlo_paired()
        b = monte_carlo_paired()
        self.assertEqual(a, b)
        self.assertEqual(a["repetitions"], 2000)
        self.assertLessEqual(a["p025"], a["p975"])
        self.assertFalse(a["promotion_eligible"])

    def test_identical_models_have_zero_delta(self):
        a = monte_carlo_paired(repetitions=100, fixtures=30,
                               challenger=(0.42, 0.28, 0.30))
        self.assertAlmostEqual(a["mean_log_loss_delta"], 0.0, places=12)

    def test_invalid_probability_rejected(self):
        with self.assertRaises(ValueError):
            monte_carlo_paired(challenger=(float("nan"), 0.2, 0.8))


if __name__ == "__main__":
    unittest.main()
