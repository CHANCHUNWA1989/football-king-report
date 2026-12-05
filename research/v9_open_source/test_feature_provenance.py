import unittest
from feature_provenance import validate_feature_snapshot


def sample():
    return {
        "fixture_id": "synthetic-1", "model_version": "v9-research",
        "prediction_captured_utc": "2026-11-30T15:00:00Z",
        "training_data_cutoff_utc": "2026-11-29T15:00:00Z",
        "features": [{"name": "form", "source_id": "offline-synthetic",
                      "observed_utc": "2026-11-28T12:00:00Z",
                      "available_utc": "2026-11-28T13:00:00Z",
                      "extracted_utc": "2026-11-29T12:00:00Z"}]
    }


class FeatureProvenanceTests(unittest.TestCase):
    def test_valid(self):
        self.assertFalse(validate_feature_snapshot(sample())["promotion_eligible"])

    def test_future_feature_rejected(self):
        x = sample()
        x["features"][0]["available_utc"] = "2026-12-01T12:00:00Z"
        with self.assertRaises(ValueError):
            validate_feature_snapshot(x)

    def test_future_training_cutoff_rejected(self):
        x = sample()
        x["training_data_cutoff_utc"] = "2026-12-01T12:00:00Z"
        with self.assertRaises(ValueError):
            validate_feature_snapshot(x)

    def test_missing_source_rejected(self):
        x = sample()
        del x["features"][0]["source_id"]
        with self.assertRaises(ValueError):
            validate_feature_snapshot(x)


if __name__ == "__main__":
    unittest.main()
