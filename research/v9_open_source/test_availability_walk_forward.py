import unittest
from datetime import datetime, timedelta, timezone
from paired_evaluation import Prediction
from availability_walk_forward import available_result_folds


class AvailabilityWalkForwardTests(unittest.TestCase):
    def setUp(self):
        base = datetime(2025, 1, 1, tzinfo=timezone.utc)
        self.predictions = [
            Prediction(f"f{i}", base + timedelta(days=i),
                       base + timedelta(days=i, hours=-2),
                       (0.4, 0.3, 0.3), i % 3) for i in range(60)]
        self.availability = {p.fixture_id: p.kickoff_utc + timedelta(hours=3)
                             for p in self.predictions}

    def test_safe_folds(self):
        folds = available_result_folds(self.predictions, self.availability,
                                      min_train=30, test_size=10)
        self.assertGreater(len(folds), 0)
        for fold in folds:
            cutoff = datetime.fromisoformat(fold["train_result_cutoff_utc"])
            self.assertTrue(all(self.availability[x] < cutoff for x in fold["train_ids"]))
            self.assertFalse(set(fold["train_ids"]) & set(fold["test_ids"]))

    def test_late_final_result_excluded(self):
        self.availability["f0"] = self.predictions[-1].kickoff_utc + timedelta(days=10)
        folds = available_result_folds(self.predictions, self.availability,
                                      min_train=30, test_size=10)
        self.assertTrue(all("f0" not in f["train_ids"] for f in folds))

    def test_missing_availability_rejected(self):
        del self.availability["f0"]
        with self.assertRaises(ValueError):
            available_result_folds(self.predictions, self.availability,
                                   min_train=30, test_size=10)


if __name__ == "__main__":
    unittest.main()
