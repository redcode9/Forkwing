"""One private directory per campaign. The sole provider delivers bounded local bytes."""
import sqlite3
from contextlib import contextmanager


@contextmanager
def transaction(path):
    db = sqlite3.connect(path)
    try:
        db.execute("PRAGMA synchronous=FULL")
        with db:
            db.execute("BEGIN IMMEDIATE")
            yield db
    finally:
        db.close()


def units(value):
    if type(value) is not int or not 0 < value < 2**63:
        raise ValueError("expected a positive integer ceiling")
    return value


class LocalProvider:
    """The provider owns the meter. No worker-supplied usage enters the book."""
    def __init__(self, path):
        self.path = path
        with transaction(path) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS receipts (
                id TEXT PRIMARY KEY NOT NULL, used INTEGER NOT NULL)""")

    def deliver(self, call, ceiling, payload):
        response = payload[:ceiling]
        with transaction(self.path) as db:
            db.execute("INSERT INTO receipts VALUES (?, ?)", (call, len(response)))
        return response


class Broker:
    def __init__(self, directory, *, call, run, campaign):
        self.book = directory / "budget.db"
        self.meter = directory / "meter.db"
        limits = units(call), units(run), units(campaign)
        with transaction(self.book) as db:
            db.execute("CREATE TABLE IF NOT EXISTS limits (per_call, per_run, campaign)")
            db.execute("""CREATE TABLE IF NOT EXISTS calls (
                id TEXT PRIMARY KEY NOT NULL, run TEXT NOT NULL, ceiling INTEGER NOT NULL,
                used INTEGER CHECK(used BETWEEN 0 AND ceiling))""")
            row = db.execute("SELECT * FROM limits").fetchone()
            if row is None:
                db.execute("INSERT INTO limits VALUES (?, ?, ?)", limits)
            elif row != limits:
                raise ValueError("campaign limits changed")
        self._provider = LocalProvider(self.meter)

    def reserve(self, run, call, ceiling):
        units(ceiling)
        if not all(isinstance(s, str) and s.strip() for s in (run, call)):
            raise ValueError("missing run or call")
        with transaction(self.book) as db, transaction(self.meter) as meter:
            self._settle(db, meter)
            single, per_run, campaign = db.execute("SELECT * FROM limits").fetchone()
            total, current = db.execute("""
                SELECT coalesce(sum(coalesce(used, ceiling)), 0),
                       coalesce(sum(coalesce(used, ceiling)) FILTER (WHERE run=?), 0)
                FROM calls""", (run,)).fetchone()
            if ceiling > min(single, per_run - current, campaign - total):
                raise PermissionError("insufficient capacity")
            db.execute("INSERT INTO calls VALUES (?, ?, ?, NULL)", (call, run, ceiling))

    def send(self, run, call, ceiling, payload):
        """No user callbacks, credential handling or network fallback."""
        if type(payload) is not bytes:
            raise TypeError("expected local bytes")
        self.reserve(run, call, ceiling)
        response = self._provider.deliver(call, ceiling, payload)
        self.reconcile()
        return response

    def reconcile(self):
        with transaction(self.book) as db, transaction(self.meter) as meter:
            self._settle(db, meter)

    @staticmethod
    def _settle(db, meter):
        count = 0
        for call, measured in meter.execute("SELECT id, used FROM receipts"):
            row = db.execute("SELECT ceiling, used FROM calls WHERE id=?", (call,)).fetchone()
            if (not row or type(measured) is not int or not 0 <= measured <= row[0]
                    or row[1] not in (None, measured)):
                raise ValueError("unmatched or conflicting receipt")
            if row[1] is None:
                db.execute("UPDATE calls SET used=? WHERE id=?", (measured, call))
            count += 1
        if db.execute("SELECT count(used) FROM calls").fetchone()[0] != count:
            raise ValueError("missing settled receipt")

    def report(self):
        with transaction(self.book) as db:
            held, used = db.execute("""
                SELECT sum(ceiling) FILTER (WHERE used IS NULL), sum(used) FROM calls
            """).fetchone()
            return dict(held=held or 0, used=used or 0)
