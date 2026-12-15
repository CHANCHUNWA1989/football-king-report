import unittest
from datetime import datetime, timezone
from paired_evaluation import Prediction
from evidence_bundle import validate_join


def data():
    captured = datetime(2026, 11, 30, 15, tzinfo=timezone.utc)
    prediction = Prediction("fixture-1", datetime(2026, 11, 30, 18, tzinfo=timezone.utc),
                            captured, (.5, .3, .2), 0)
    feature = {
        "fixture_id": "fixture-1", "model_version": "v9",
        "prediction_captured_utc": "2026-11-30T15:00:00Z",
        "training_data_cutoff_utc": "2026-11-29T15:00:00Z",
        "features": [{"name": "form", "source_id": "offline-test",
                      "observed_utc": "2026-11-28T10:00:00Z",
                      "available_utc": "2026-11-28T11:00:00Z",
                      "extracted_utc": "2026-11-29T10:00:00Z"}]
    }
    return prediction, feature


class BundleTests(unittest.TestCase):
    def test_valid_join(self):
        prediction, feature = data()
        self.assertFalse(validate_join(prediction, feature, expected_model="v9")["promotion_eligible"])

    def test_fixture_mismatch(self):
        prediction, feature = data()
        feature["fixture_id"] = "other"
        with self.assertRaises(ValueError):
            validate_join(prediction, feature, expected_model="v9")

    def test_capture_mismatch(self):
        prediction, feature = data()
        feature["prediction_captured_utc"] = "2026-11-30T15:01:00Z"
        with self.assertRaises(ValueError):
            validate_join(prediction, feature, expected_model="v9")

    def test_model_mismatch(self):
        prediction, feature = data()
        with self.assertRaises(ValueError):
            validate_join(prediction, feature, expected_model="v8")


if __name__ == "__main__":
    unittest.main()
