import unittest
from historical_replay_readiness import audit_replay_readiness


class HistoricalReplayReadinessTests(unittest.TestCase):
    def test_missing_pre_kickoff_evidence_is_not_filled_from_result(self):
        result = audit_replay_readiness([{"fixture_id": "2026-11-28-match-1",
                                          "kickoff_utc": "2026-11-28T18:00:00Z",
                                          "home_goals": 2, "away_goals": 0}])
        self.assertEqual(result["structurally_ready_count"], 0)
        self.assertIn("valid_pre_kickoff_probs_1x2", result["fixtures"][0]["missing"])
        self.assertIn("independently_verified_pre_kickoff_archive", result["fixtures"][0]["missing"])
        self.assertEqual(result["fixtures"][0]["certified_oos_sample_increment"], 0)
        self.assertEqual(result["production_gate"], "HOLD/DISABLED")

    def test_post_kickoff_prediction_is_rejected_even_with_other_metadata(self):
        row = {"fixture_id": "f1", "kickoff_utc": "2026-11-29T18:00:00Z",
               "prediction_captured_utc": "2026-11-29T19:00:00+01:00",
               "inputs_captured_utc": "2026-11-29T17:00:00Z",
               "model_version": "v9.2", "input_archive_sha256": "a" * 64,
               "prediction_archive_sha256": "b" * 64,
               "probs_1x2": [0.4, 0.3, 0.3],
               "independent_archive_verified": True}
        result = audit_replay_readiness([row])
        self.assertEqual(result["structurally_ready_count"], 0)
        self.assertIn("verified_pre_kickoff_prediction_timestamp", result["fixtures"][0]["missing"])

    def test_forged_archive_verified_flag_is_never_trusted(self):
        row = {"fixture_id": "f-spoof", "kickoff_utc": "2026-11-29T18:00:00Z",
               "prediction_captured_utc": "2026-11-29T16:00:00Z",
               "inputs_captured_utc": "2026-11-29T15:00:00Z",
               "model_version": "synthetic-v9",
               "input_archive_sha256": "a" * 64,
               "prediction_archive_sha256": "b" * 64,
               "probs_1x2": [0.4, 0.3, 0.3],
               "independent_archive_verified": True}
        result = audit_replay_readiness([row])
        self.assertEqual(result["structurally_ready_count"], 0)
        self.assertIn("independently_verified_pre_kickoff_archive",
                      result["fixtures"][0]["missing"])
        self.assertEqual(result["fixtures"][0]["certified_oos_sample_increment"], 0)

    def test_duplicate_fixture_rejected(self):
        with self.assertRaises(ValueError):
            audit_replay_readiness([{"fixture_id": "f1"}, {"fixture_id": "f1"}])

    def test_duplicate_canonical_match_rejected_across_ids(self):
        rows = [{"fixture_id": "source-a-123", "canonical_match_key": "league:2026-11-29:home:away"},
                {"fixture_id": "source-b-456", "canonical_match_key": "LEAGUE:2026-11-29:HOME:AWAY"}]
        with self.assertRaises(ValueError):
            audit_replay_readiness(rows)

    def test_missing_canonical_key_blocks_readiness(self):
        result = audit_replay_readiness([{"fixture_id": "f1"}])
        self.assertIn("canonical_match_key", result["fixtures"][0]["missing"])

    def test_empty_does_not_claim_success(self):
        result = audit_replay_readiness([])
        self.assertEqual(result["fixture_count"], 0)
        self.assertEqual(result["structurally_ready_count"], 0)


if __name__ == "__main__":
    unittest.main()
