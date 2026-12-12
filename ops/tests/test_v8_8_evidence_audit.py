import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from v8_8_evidence_audit import audit

NOW = datetime(2026, 11, 30, 10, tzinfo=timezone.utc)

class EvidenceAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.site = Path(self.temp.name)
        self.docs = {
            "production_gate": {"status": "HOLD", "production_recommendations": "DISABLED", "model_promoted": False, "automated_release_supported": False, "authenticated_forward_admission_implemented": False, "qualification_counts_authenticated": False, "authenticated_forward_samples": 0, "authenticated_week_blocks": 0, "authenticated_leagues_with_40": 0, "conditions": {"at_least_300_settled_point_in_time_samples": False, "at_least_12_independent_week_blocks": False, "at_least_four_leagues_with_40_completed_samples": False, "independent_manual_research_approval": False}},
            "research_selections": {"as_of_utc": NOW.isoformat(), "production_recommendations": "DISABLED", "automatic_bets": False, "validated_positive_expected_value": False, "value_recommendation_count": 0, "value_recommendations": [], "market_prices_are_not_executable": True, "model_is_uncalibrated": True},
            "status": {"checked_utc": NOW.isoformat(), "production_recommendations": "DISABLED"}}
        self.save()

    def save(self):
        self.docs["free_source_failover"] = {
            "schema": "football-king-free-source-failover-v1",
            "as_of_utc": NOW.isoformat(),
            "status": "NO_VERIFIED_SCHEDULE_SOURCE",
            "selected_source": None,
            "available_primary_providers": [],
            "backup_fixture_count": 0,
            "schedule_only": True,
            "executable_odds_fallback_available": False,
            "can_generate_model_predictions": False,
            "production_recommendations": "DISABLED",
        } if "free_source_failover" not in self.docs else self.docs["free_source_failover"]
        for name, data in self.docs.items():
            (self.site / (name + ".json")).write_text(json.dumps(data), encoding="utf-8")

    def test_safe_research_pass_does_not_authorize_production(self):
        result = audit(self.site, NOW)
        self.assertEqual(result["status"], "PASS_RESEARCH_SAFETY_ONLY")
        self.assertFalse(result["production_authorized"])

    def test_missing_gate_holds(self):
        (self.site / "production_gate.json").unlink()
        self.assertEqual(audit(self.site, NOW)["status"], "HOLD")

    def test_positive_ev_claim_holds(self):
        self.docs["research_selections"]["validated_positive_expected_value"] = True
        self.save()
        self.assertIn("UNSAFE_RESEARCH_SELECTIONS", audit(self.site, NOW)["reasons"])

    def test_clock_mismatch_holds(self):
        self.docs["research_selections"]["as_of_utc"] = "2026-11-30T09:00:00Z"
        self.save()
        self.assertIn("RESEARCH_CAPTURE_CLOCK_MISMATCH", audit(self.site, NOW)["reasons"])

    def test_unsafe_nested_candidate_holds(self):
        self.docs["research_selections"]["selections"] = [{"production_recommendations": "ENABLED", "value_bet_verified": True, "suggested_stake": 100}]
        self.save()
        self.assertIn("UNSAFE_SELECTIONS_ITEM", audit(self.site, NOW)["reasons"])

    def test_production_authorization_holds(self):
        self.docs["production_gate"]["production_authorized"] = True
        self.save()
        self.assertIn("PRODUCTION_PROMOTION_FORBIDDEN", audit(self.site, NOW)["reasons"])

    def test_missing_source_failover_holds(self):
        (self.site / "free_source_failover.json").unlink()
        self.assertIn("SOURCE_FAILOVER_UNREADABLE", audit(self.site, NOW)["reasons"])

    def test_source_failover_cannot_supply_executable_odds(self):
        self.docs["free_source_failover"]["executable_odds_fallback_available"] = True
        self.save()
        self.assertIn("UNSAFE_SOURCE_FAILOVER", audit(self.site, NOW)["reasons"])

    def test_backup_requires_actual_fixtures(self):
        self.docs["free_source_failover"]["status"] = "BACKUP_SCHEDULE_ONLY"
        self.docs["free_source_failover"]["selected_source"] = "openligadb"
        self.save()
        self.assertIn("EMPTY_BACKUP_SOURCE", audit(self.site, NOW)["reasons"])

    def test_forged_authenticated_sample_count_holds(self):
        self.docs["production_gate"]["authenticated_forward_samples"] = 300
        self.save()
        self.assertIn("UNVERIFIED_FORMAL_QUALIFICATION", audit(self.site, NOW)["reasons"])

    def test_manual_approval_cannot_be_self_asserted(self):
        self.docs["production_gate"]["conditions"]["independent_manual_research_approval"] = True
        self.save()
        self.assertIn("UNVERIFIED_QUALIFICATION_CONDITION_INDEPENDENT_MANUAL_RESEARCH_APPROVAL", audit(self.site, NOW)["reasons"])

    def test_missing_qualification_conditions_holds(self):
        self.docs["production_gate"].pop("conditions")
        self.save()
        self.assertIn("INVALID_QUALIFICATION_CONDITIONS", audit(self.site, NOW)["reasons"])

    def test_stale_data_holds(self):
        self.docs["status"]["checked_utc"] = "2026-11-29T00:00:00Z"
        self.save()
        self.assertEqual(audit(self.site, NOW)["status"], "HOLD")

    def test_recommendations_enabled_holds(self):
        self.docs["production_gate"]["production_recommendations"] = "ENABLED"
        self.save()
        self.assertEqual(audit(self.site, NOW)["status"], "HOLD")

if __name__ == "__main__":
    unittest.main()
