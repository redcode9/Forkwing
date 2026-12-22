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
