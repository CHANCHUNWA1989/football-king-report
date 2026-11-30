import unittest
from research_model_router import predict_research_1x2


class ResearchRouterTests(unittest.TestCase):
    def test_dc_method(self):
        r = predict_research_1x2(method="dixon_coles_tau",
                                 home_rate=1.4, away_rate=1.1, rho=-0.1)
        self.assertAlmostEqual(sum(r["probs"]), 1)
        self.assertFalse(r["rho_fitted"])

    def test_poisson_method(self):
        class Result:
            home_win, draw, away_win = .5, .3, .2
        class Model:
            def predict(self, home, away):
                return Result()
        r = predict_research_1x2(method="penaltyblog_poisson",
                                 model=Model(), home_team="A", away_team="B")
        self.assertEqual(r["probs"], [.5, .3, .2])
        self.assertFalse(r["promotion_eligible"])

    def test_unknown_method(self):
        with self.assertRaises(ValueError):
            predict_research_1x2(method="production")

    def test_missing_rho(self):
        with self.assertRaises(ValueError):
            predict_research_1x2(method="dixon_coles_tau",
                                 home_rate=1.4, away_rate=1.1)


if __name__ == "__main__":
    unittest.main()
