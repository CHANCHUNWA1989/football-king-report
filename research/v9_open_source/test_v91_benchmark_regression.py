"""Regression tests for the V9.1 benchmark, using small synthetic workloads."""
import math
import unittest
from benchmark_v91_manifest import measure_manifest_load


class BenchmarkRegressionTests(unittest.TestCase):
    def test_measurement_schema_and_resource_accounting(self):
        report = measure_manifest_load(30)
        self.assertEqual(report["synthetic_fixture_count"], 30)
        self.assertEqual(len(report["manifest_sha256"]), 64)
        self.assertEqual(report["production_gate"], "HOLD/DISABLED")
        self.assertTrue(report["research_only"])
        for key in ("build_seconds", "elapsed_seconds", "total_seconds", "peak_traced_mib"):
            self.assertTrue(math.isfinite(report[key]))
            self.assertGreaterEqual(report[key], 0)
        self.assertGreaterEqual(report["total_seconds"] + 0.001,
                                report["build_seconds"] + report["elapsed_seconds"])

    def test_same_input_has_same_manifest_hash(self):
        a = measure_manifest_load(30)
        b = measure_manifest_load(30)
        self.assertEqual(a["manifest_sha256"], b["manifest_sha256"])

    def test_reject_invalid_workload(self):
        for n in (0, -1, 1.5, True):
            with self.subTest(n=n), self.assertRaises(ValueError):
                measure_manifest_load(n)


if __name__ == "__main__":
    unittest.main()
