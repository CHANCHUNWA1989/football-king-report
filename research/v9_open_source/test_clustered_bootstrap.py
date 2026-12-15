import unittest
from clustered_bootstrap import clustered_paired_bootstrap


class ClusterBootstrapTests(unittest.TestCase):
    def setUp(self):
        self.data = {f"season-{i}": [-0.1] * 8 for i in range(5)}

    def test_deterministic(self):
        self.assertEqual(clustered_paired_bootstrap(self.data, repetitions=200),
                         clustered_paired_bootstrap(self.data, repetitions=200))

    def test_constant_differences(self):
        result = clustered_paired_bootstrap(self.data, repetitions=200)
        self.assertEqual(result["sample_size"], 40)
        self.assertEqual(result["cluster_count"], 5)
        self.assertAlmostEqual(result["cluster_bootstrap_95pct_ci"][0], -0.1)
        self.assertAlmostEqual(result["cluster_bootstrap_95pct_ci"][1], -0.1)
        self.assertFalse(result["promotion_eligible"])

    def test_reject_insufficient_clusters(self):
        with self.assertRaises(ValueError):
            clustered_paired_bootstrap({"one": [0.0] * 40})

    def test_reject_nonfinite(self):
        self.data["season-1"] = [float("nan")] * 8
        with self.assertRaises(ValueError):
            clustered_paired_bootstrap(self.data)


if __name__ == "__main__":
    unittest.main()
