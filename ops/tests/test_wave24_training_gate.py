from dataclasses import replace
from datetime import datetime, timedelta, timezone
import unittest
from ops.wave24_training_gate import TrainingResult, training_gate


class TrainingGateTests(unittest.TestCase):
    def setUp(self):
        k = datetime(2026, 1, 2, tzinfo=timezone.utc)
        self.args = dict(target_fixture_id="target", target_kickoff=k,
                         cutoff=k-timedelta(hours=1), fitted=k-timedelta(hours=2))
        self.row = TrainingResult("past", k-timedelta(days=1),
                                  k-timedelta(hours=22), k-timedelta(hours=21),
                                  k-timedelta(hours=20))

    def test_valid(self):
        result = training_gate([self.row], **self.args)
        self.assertEqual(result["training_count"], 1)
        self.assertFalse(result["source_authenticated"])
        self.assertEqual(result["production_recommendations"], "DISABLED")

    def test_leakage(self):
        for rows in ([], [self.row, self.row],
                     [replace(self.row, fixture_id="target")],
                     [replace(self.row, ingested=self.args["cutoff"])],
                     [replace(self.row, observed=self.row.kickoff)],
                     [replace(self.row, finished=self.row.kickoff)],
                     [replace(self.row, observed=self.row.observed.replace(tzinfo=None))]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                training_gate(rows, **self.args)

    def test_late_fit(self):
        with self.assertRaises(ValueError):
            training_gate([self.row], **dict(self.args, fitted=self.args["target_kickoff"]))
