"""Research-only end-to-end synthetic model comparison integration check.

Fits upstream models and scores them on identical synthetic fixtures.
These fixtures carry no independent performance evidence.
"""
import unittest
from datetime import datetime, timedelta, timezone
import penaltyblog_adapter
from research_model_router import predict_research_1x2
from paired_evaluation import Prediction, compare_paired


class SyntheticPairedModelIntegration(unittest.TestCase):
    def setUp(self):
        self.base = datetime(2025, 1, 1, tzinfo=timezone.utc)
        teams = ("Alpha", "Bravo", "Charlie", "Delta")
        history = []
        for i in range(100):
            h, a = teams[i % 4], teams[(i + 1 + (i // 4) % 3) % 4]
            if h == a:
                a = teams[(i + 2) % 4]
            history.append({"kickoff_utc": self.base + timedelta(days=i),
                            "final_available_utc": self.base + timedelta(days=i, hours=3),
                            "home_team": h, "away_team": a,
                            "home_goals": (i * 3 + 1) % 4,
                            "away_goals": (i * 7 + 2) % 3})
        self.cutoff = self.base + timedelta(days=110)
        self.history = history
        self.teams = teams

    def compare_challenger(self, **method_args):
        model = penaltyblog_adapter.fit_penaltyblog_poisson(self.history, captured_utc=self.cutoff)
        baseline, challenger = [], []
        for i in range(35):
            kickoff = self.base + timedelta(days=111 + i)
            captured = kickoff - timedelta(hours=2)
            home, away = self.teams[i % 4], self.teams[(i + 1) % 4]
            old = predict_research_1x2(method="penaltyblog_poisson",
                                      model=model, home_team=home, away_team=away)
            new = predict_research_1x2(home_team=home, away_team=away, **method_args)
            self.assertFalse(new["promotion_eligible"])
            outcome = i % 3
            baseline.append(Prediction(f"synthetic-{i}", kickoff, captured,
                                       tuple(old["probs"]), outcome))
            challenger.append(Prediction(f"synthetic-{i}", kickoff, captured,
                                         tuple(new["probs"]), outcome))
        result = compare_paired(baseline, challenger)
        self.assertEqual(result["sample_size"], 35)
        self.assertFalse(result["promotion_eligible"])
        self.assertIsNotNone(result["exploratory_normal_95pct_ci"])

    def test_real_poisson_vs_dc_probabilities(self):
        self.compare_challenger(method="dixon_coles_tau", home_rate=1.4, away_rate=1.1, rho=-0.1)

    def test_real_penaltyblog_bivariate_poisson_fit(self):
        from penaltyblog.models import BivariatePoissonGoalModel

        model = penaltyblog_adapter.fit_penaltyblog_bivariate_poisson(self.history, captured_utc=self.cutoff)
        self.assertIsInstance(model, BivariatePoissonGoalModel)
        self.compare_challenger(method="penaltyblog_bivariate_poisson", model=model)

    def test_routes_reject_swapped_penaltyblog_models(self):
        baseline = penaltyblog_adapter.fit_penaltyblog_poisson(self.history, captured_utc=self.cutoff)
        challenger = penaltyblog_adapter.fit_penaltyblog_bivariate_poisson(self.history, captured_utc=self.cutoff)
        for method, model in (("penaltyblog_bivariate_poisson", baseline),
                              ("penaltyblog_poisson", challenger)):
            with self.subTest(method=method), self.assertRaises(ValueError):
                predict_research_1x2(method=method, model=model, home_team="Alpha", away_team="Bravo")

    def test_poisson_route_rejects_penaltyblog_dixon_coles_model(self):
        from penaltyblog.models import DixonColesGoalModel

        model = DixonColesGoalModel(
            [row["home_goals"] for row in self.history],
            [row["away_goals"] for row in self.history],
            [row["home_team"] for row in self.history],
            [row["away_team"] for row in self.history],
        )
        model.fit()
        penaltyblog_adapter.predict_1x2(model, "Alpha", "Bravo")
        with self.assertRaises(ValueError):
            predict_research_1x2(method="penaltyblog_poisson", model=model,
                                 home_team="Alpha", away_team="Bravo")


if __name__ == "__main__":
    unittest.main()
