import unittest
from datetime import datetime, timedelta, timezone
from paired_evaluation import Prediction
from walk_forward import walk_forward_folds


class WalkForwardTests(unittest.TestCase):
    def setUp(self):
        base = datetime(2025, 1, 1, tzinfo=timezone.utc)
        self.predictions = [
            Prediction(str(i), base + timedelta(days=i),
                       base + timedelta(days=i, hours=-2),
                       (.5, .3, .2), i % 3) for i in range(65)
        ]

    def test_nonoverlapping_chronological_folds(self):
        folds = walk_forward_folds(self.predictions, min_train=30, test_size=10)
        self.assertGreater(len(folds), 0)
        for fold in folds:
            self.assertFalse(set(fold["train_ids"]) & set(fold["test_ids"]))
            self.assertFalse(fold["promotion_eligible"])

    def test_reject_duplicates(self):
        with self.assertRaises(ValueError):
            walk_forward_folds(self.predictions + [self.predictions[0]])

    def test_reject_too_few(self):
        with self.assertRaises(ValueError):
            walk_forward_folds(self.predictions[:10])


if __name__ == "__main__":
    unittest.main()
