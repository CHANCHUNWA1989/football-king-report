"""Research evidence authentication. Keys must be supplied by a trusted runtime."""
import hashlib
import hmac
import json
from cost_gate import allow_request

def verify_evidence(evidence, signature, key, now=None):
    if not isinstance(evidence, dict) or not isinstance(signature, str) or not isinstance(key, bytes) or len(key) < 32:
        return False
    try:
        payload = json.dumps(evidence, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
        expected = hmac.new(key, payload, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature) and allow_request(evidence, now)
    except (TypeError, ValueError, UnicodeError):
        return False
