"""Persistent single-host quota reservations using SQLite transactions."""
import sqlite3

class PersistentQuota:
    def __init__(self, path, limit):
        if type(limit) is not int or limit < 0:
            raise ValueError("invalid quota")
        self.path = path
        with sqlite3.connect(path, timeout=10) as db:
            db.execute("CREATE TABLE IF NOT EXISTS quota (id INTEGER PRIMARY KEY CHECK(id=1), remaining INTEGER NOT NULL CHECK(remaining>=0))")
            db.execute("CREATE TABLE IF NOT EXISTS reservations (request_id TEXT PRIMARY KEY, units INTEGER NOT NULL CHECK(units>0))")
            db.execute("INSERT OR IGNORE INTO quota VALUES (1, ?)", (limit,))

    def reserve(self, request_id, units=1):
        if not isinstance(request_id, str) or not request_id or type(units) is not int or units <= 0:
            return False
        try:
            with sqlite3.connect(self.path, timeout=10) as db:
                db.execute("BEGIN IMMEDIATE")
                if db.execute("SELECT 1 FROM reservations WHERE request_id=?", (request_id,)).fetchone():
                    return False
                if db.execute("UPDATE quota SET remaining=remaining-? WHERE id=1 AND remaining>=?", (units, units)).rowcount != 1:
                    return False
                db.execute("INSERT INTO reservations VALUES (?, ?)", (request_id, units))
                return True
        except (sqlite3.Error, OverflowError):
            return False
