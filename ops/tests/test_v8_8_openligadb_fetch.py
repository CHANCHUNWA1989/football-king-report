import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from ops.v8_8_openligadb_fetch import fetch_match, _NoRedirect

def sample(match_id=83246):
    return json.dumps({"matchID": match_id, "matchIsFinished": True,
                       "team1": {"teamId": 1, "teamName": "A"},
                       "team2": {"teamId": 2, "teamName": "B"},
                       "matchResults": [{"resultTypeID": 2, "pointsTeam1": 1, "pointsTeam2": 0}]}).encode()

class FakeResponse:
    status = 200
    def __init__(self, raw, final_url="https://api.openligadb.de/getmatchdata/83246"):
        self.raw = raw
        self.final_url = final_url
    def geturl(self): return self.final_url
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self, limit): return self.raw[:limit]

class FetchTests(unittest.TestCase):
    def test_matching_source_preserves_raw_bytes(self):
        raw, report = fetch_match(83246, opener=lambda request, timeout: FakeResponse(sample()),
                                  collected="2026-11-30T12:00:00Z")
        self.assertEqual(raw, sample())
        self.assertEqual(report["authenticated_samples"], 0)
        self.assertFalse(report["independently_verified"])

    def test_wrong_event_identity_rejected(self):
        with self.assertRaisesRegex(ValueError, "MATCH_ID_RESPONSE_MISMATCH"):
            fetch_match(83246, opener=lambda request, timeout: FakeResponse(sample(83248)),
                        collected="2026-11-30T12:00:00Z")

    def test_oversized_response_rejected(self):
        with self.assertRaisesRegex(ValueError, "OVERSIZED_RESPONSE"):
            fetch_match(83246, opener=lambda request, timeout: FakeResponse(b"x" * (2*1024*1024+1)))

    def test_redirect_to_untrusted_host_rejected(self):
        with self.assertRaisesRegex(ValueError, "SOURCE_REDIRECT_NOT_ALLOWED"):
            fetch_match(83246, opener=lambda request, timeout: FakeResponse(sample(), "https://mirror.example.org/83246"))

    def test_redirect_to_same_host_different_path_rejected(self):
        with self.assertRaisesRegex(ValueError, "SOURCE_REDIRECT_NOT_ALLOWED"):
            fetch_match(83246, opener=lambda request, timeout: FakeResponse(sample(), "https://api.openligadb.de/getmatchdata/83248"))

    def test_redirect_handler_never_follows(self):
        handler = _NoRedirect()
        self.assertIsNone(handler.redirect_request(None, None, 302, "Found", {}, "https://evil.example/"))

    def test_invalid_id_rejected_before_network(self):
        with self.assertRaises(ValueError):
            fetch_match(-1, opener=lambda *args, **kwargs: self.fail("network called"))

    def test_boolean_id_rejected_before_network(self):
        with self.assertRaisesRegex(ValueError, "INVALID_MATCH_ID"):
            fetch_match(True, opener=lambda *args, **kwargs: self.fail("network called"))

    def test_id_above_int32_rejected_before_network(self):
        with self.assertRaisesRegex(ValueError, "INVALID_MATCH_ID"):
            fetch_match(2147483648, opener=lambda *args, **kwargs: self.fail("network called"))

    def test_non_200_response_rejected(self):
        response = FakeResponse(sample())
        response.status = 503
        with self.assertRaisesRegex(ValueError, "NON_200_RESPONSE"):
            fetch_match(83246, opener=lambda request, timeout: response)

    def test_redirect_handler_rejects_all_common_redirect_codes(self):
        handler = _NoRedirect()
        for status in (301, 302, 303, 307, 308):
            with self.subTest(status=status):
                self.assertIsNone(handler.redirect_request(None, None, status, "Redirect", {}, "https://evil.example/"))
