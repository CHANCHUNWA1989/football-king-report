"""Process-local research quota reservations; no external execution."""
from threading import Lock

class QuotaGuard:
    def __init__(self, limit):
        if type(limit) is not int or limit < 0:
            raise ValueError("invalid quota")
        self._remaining = limit
        self._lock = Lock()
        self._seen = set()

    def reserve(self, request_id, units=1):
        if not isinstance(request_id, str) or not request_id or type(units) is not int or units <= 0:
            return False
        with self._lock:
            if request_id in self._seen or units > self._remaining:
                return False
            self._remaining -= units
            self._seen.add(request_id)
            return True

    @property
    def remaining(self):
        with self._lock:
            return self._remaining
