import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

from bench.broker import Broker


class Budget(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.broker = Broker(self.root, call=5, run=6, campaign=8)

    def test_race_for_last_capacity(self):
        barrier = Barrier(2)

        def worker(name):
            barrier.wait()
            try:
                return self.broker.send(name, name, 5, b"12345")
            except PermissionError:
                return None

        with ThreadPoolExecutor(2) as pool:
            self.assertCountEqual(pool.map(worker, ["a", "b"]), [None, b"12345"])
        self.assertEqual(self.broker.report(), {"held": 0, "used": 5})

    def test_enforce_before_start(self):
        for limit in (None, True, 0, -1, 6, 2**63):
            with self.assertRaises((PermissionError, ValueError)):
                self.broker.send("r", "c", limit, b"x")
        self.assertEqual(self.broker.send("r", "c", 5, b"123456"), b"12345")
        with self.assertRaises(PermissionError):
            self.broker.send("r", "d", 2, b"x")
        self.assertEqual(self.broker.send("s", "d", 3, b"1"), b"1")
        with self.assertRaises(ValueError):
            Broker(self.root, call=6, run=6, campaign=8)

    def test_process_exit_and_idempotent_recovery(self):
        code = """
import os, sys
from pathlib import Path
from bench.broker import Broker
broker = Broker(Path(sys.argv[1]), call=5, run=6, campaign=8)
broker.reserve("r", "a", 3)
broker.reconcile = lambda: os._exit(19)
broker.send("s", "b", 5, b"12")
"""
        self.assertEqual(subprocess.run([sys.executable, "-c", code, self.root]).returncode, 19)
        self.assertEqual(self.broker.report(), {"held": 8, "used": 0})
        for _ in range(2):
            self.broker.reconcile()
            self.assertEqual(self.broker.report(), {"held": 3, "used": 2})
        with self.assertRaises(sqlite3.IntegrityError):
            self.broker.send("r", "a", 1, b"x")
        with sqlite3.connect(self.root / "meter.db") as db:
            db.execute("UPDATE receipts SET used=1")
        with self.assertRaises(ValueError):
            self.broker.reconcile()

    def test_bad_receipt_rolls_back_whole_batch(self):
        self.broker.reserve("r", "a", 3)
        self.broker.reserve("r", "b", 3)
        with sqlite3.connect(self.root / "meter.db") as db:
            db.executemany("INSERT INTO receipts VALUES (?, ?)", [("a", 1), ("b", 4)])
        with self.assertRaises(ValueError):
            self.broker.reconcile()
        self.assertEqual(self.broker.report(), {"held": 6, "used": 0})
        with self.assertRaises(ValueError):
            self.broker.send("s", "c", 1, b"x")
        with sqlite3.connect(self.root / "meter.db") as db:
            self.assertEqual(db.execute("SELECT count(*) FROM receipts").fetchone()[0], 2)
