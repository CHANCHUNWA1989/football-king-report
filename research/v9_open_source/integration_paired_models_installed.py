"""Research-only end-to-end synthetic model comparison integration check.

Fits real penaltyblog Poisson, then scores Poisson vs DC-tau using same
synthetic fixtures. This is NOT a real out-of-sample performance claim.
"""
import unittest
from datetime import datetime, timedelta, timezone
from penaltyblog_adapter import fit_penaltyblog_poisson
from research_model_router import predict_research_1x2
from paired_evaluation import Prediction, compare_paired


class SyntheticPairedModelIntegration(unittest.TestCase):
    def test_real_poisson_vs_dc_probabilities(self):
        base = datetime(2025, 1, 1, tzinfo=timezone.utc)
        teams = ("Alpha", "Bravo", "Charlie", "Delta")
        history = []
        for i in range(100):
            h, a = teams[i % 4], teams[(i + 1 + (i // 4) % 3) % 4]
            if h == a:
                a = teams[(i + 2) % 4]
            history.append({"kickoff_utc": base + timedelta(days=i),
                            "final_available_utc": base + timedelta(days=i, hours=3),
                            "home_team": h, "away_team": a,
                            "home_goals": (i * 3 + 1) % 4,
                            "away_goals": (i * 7 + 2) % 3})
        cutoff = base + timedelta(days=110)
        model = fit_penaltyblog_poisson(history, captured_utc=cutoff)
        baseline, challenger = [], []
        for i in range(35):
            kickoff = base + timedelta(days=111 + i)
            captured = kickoff - timedelta(hours=2)
            home, away = teams[i % 4], teams[(i + 1) % 4]
            old = predict_research_1x2(method="penaltyblog_poisson",
                                      model=model, home_team=home, away_team=away)
            new = predict_research_1x2(method="dixon_coles_tau",
                                      home_rate=1.4, away_rate=1.1, rho=-0.1)
            outcome = i % 3
            baseline.append(Prediction(f"synthetic-{i}", kickoff, captured,
                                       tuple(old["probs"]), outcome))
            challenger.append(Prediction(f"synthetic-{i}", kickoff, captured,
                                         tuple(new["probs"]), outcome))
        result = compare_paired(baseline, challenger)
        self.assertEqual(result["sample_size"], 35)
        self.assertFalse(result["promotion_eligible"])
        self.assertIsNotNone(result["exploratory_normal_95pct_ci"])


if __name__ == "__main__":
    unittest.main()
