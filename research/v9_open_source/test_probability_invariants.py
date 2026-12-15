"""Independent offline score-grid invariant tests; no market or production data."""
import math
import unittest


def poisson_pmf(k, rate):
    return math.exp(-rate) * rate**k / math.factorial(k)


def score_grid(home_rate, away_rate, max_goals=12):
    assert home_rate > 0 and away_rate > 0
    return [[poisson_pmf(i, home_rate) * poisson_pmf(j, away_rate)
             for j in range(max_goals + 1)] for i in range(max_goals + 1)]


def dixon_coles_tau(i, j, home_rate, away_rate, rho):
    if i == 0 and j == 0:
        return 1 - home_rate * away_rate * rho
    if i == 0 and j == 1:
        return 1 + home_rate * rho
    if i == 1 and j == 0:
        return 1 + away_rate * rho
    if i == 1 and j == 1:
        return 1 - rho
    return 1.0


class ProbabilityInvariants(unittest.TestCase):
    def test_grid_normalization_and_1x2(self):
        grid = score_grid(1.45, 1.10)
        total = sum(map(sum, grid))
        self.assertAlmostEqual(total, 1, delta=1e-7)
        home = sum(p for i, row in enumerate(grid) for j, p in enumerate(row) if i > j)
        draw = sum(p for i, row in enumerate(grid) for j, p in enumerate(row) if i == j)
        away = sum(p for i, row in enumerate(grid) for j, p in enumerate(row) if i < j)
        self.assertAlmostEqual(home + draw + away, total, places=12)

    def test_dixon_coles_zero_rho_identity(self):
        for i in range(5):
            for j in range(5):
                self.assertEqual(dixon_coles_tau(i, j, 1.4, 1.1, 0.0), 1.0)

    def test_dixon_coles_low_score_mass_conservation(self):
        home_rate, away_rate, rho = 1.4, 1.1, -0.1
        grid = score_grid(home_rate, away_rate)
        base = sum(map(sum, grid))
        adjusted = sum(p * dixon_coles_tau(i, j, home_rate, away_rate, rho)
                       for i, row in enumerate(grid) for j, p in enumerate(row))
        self.assertAlmostEqual(base, adjusted, places=12)
        self.assertTrue(all(p * dixon_coles_tau(i, j, home_rate, away_rate, rho) >= 0
                            for i, row in enumerate(grid) for j, p in enumerate(row)))

    def test_home_away_symmetry(self):
        a, b = score_grid(1.2, 1.8), score_grid(1.8, 1.2)
        for i in range(13):
            for j in range(13):
                self.assertAlmostEqual(a[i][j], b[j][i], places=12)


if __name__ == "__main__":
    unittest.main()
