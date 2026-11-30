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
            "production_gate": {"status": "HOLD", "production_recommendations": "DISABLED", "model_promoted": False, "automated_release_supported": False},
            "research_selections": {"as_of_utc": NOW.isoformat(), "production_recommendations": "DISABLED", "automatic_bets": False, "validated_positive_expected_value": False, "value_recommendation_count": 0, "value_recommendations": [], "market_prices_are_not_executable": True, "model_is_uncalibrated": True},
            "status": {"checked_utc": NOW.isoformat(), "production_recommendations": "DISABLED"}}
        self.save()

    def save(self):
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
