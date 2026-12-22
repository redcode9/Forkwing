"""Durable journal gates and cooperative fixture cleanup using inherited leases."""
import fcntl
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from skills.forkwing.scripts.recovery import journal
from skills.forkwing.scripts.recovery.database import transaction

_FIXTURE = r'''import os, subprocess, sys
read_fd, lease_fd = map(int, sys.argv[1:])
child = subprocess.Popen([sys.executable, '-c', 'import os,sys; os.read(int(sys.argv[1]), 1)', str(read_fd)], pass_fds=(read_fd, lease_fd))
print(child.pid, flush=True)
os.read(read_fd, 1)
child.wait()
'''


class Supervisor:
    def __init__(self, lease_fd, live_fd):
        self.identity = (os.fstat(lease_fd).st_dev, os.fstat(lease_fd).st_ino)
        self._live_fd = live_fd
        read_fd, self._write_fd = os.pipe()
        try:
            self._child = subprocess.Popen([sys.executable, '-c', _FIXTURE, str(read_fd), str(lease_fd)], pass_fds=(read_fd, lease_fd), stdout=subprocess.PIPE, text=True)
        except BaseException:
            os.close(self._write_fd)
            raise
        finally:
            os.close(read_fd)
        try:
            self.descendant = int(self._child.stdout.readline())
            if self.descendant <= 0:
                raise RuntimeError('fixture did not start')
        except BaseException:
            os.close(self._write_fd)
            self._write_fd = None
            self._child.wait(timeout=5)
            raise
        finally:
            self._child.stdout.close()

    def close(self):
        if self._write_fd is not None:
            os.close(self._write_fd)
            self._write_fd = None
        self._child.wait(timeout=5)
        if self._live_fd is not None:
            os.close(self._live_fd)
            self._live_fd = None


def start(database, operation, attempt, deadline, owner):
    if not all(isinstance(s, str) and s for s in (operation, attempt, owner)):
        raise ValueError('operation, attempt and owner required')
    if not isinstance(deadline, (int, float)) or not math.isfinite(deadline):
        raise ValueError('finite deadline required')
    fd, lease = tempfile.mkstemp(prefix='checkpoint-lease-', dir=str(Path(database).resolve().parent))
    fcntl.flock(fd, fcntl.LOCK_SH)
    info = os.fstat(fd)
    live = lease + '.live'
    live_fd = os.open(live, os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600)
    fcntl.flock(live_fd, fcntl.LOCK_EX)
    supervisor = None
    persisted = False
    try:
        with transaction(database) as db:
            db.execute('CREATE TABLE IF NOT EXISTS checkpoints (operation TEXT PRIMARY KEY, attempt TEXT NOT NULL, deadline REAL NOT NULL, state TEXT NOT NULL, owner TEXT NOT NULL, lease TEXT NOT NULL, device INTEGER NOT NULL, inode INTEGER NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS checkpoint_events (operation TEXT NOT NULL, event TEXT NOT NULL)')
            if db.execute('SELECT 1 FROM journal WHERE id = ? AND state = ?', (operation, 'prepared')).fetchone() is None:
                raise ValueError('prepared journal operation required')
            if db.execute('SELECT 1 FROM reservations WHERE owner = ?', (owner,)).fetchone() is None:
                raise ValueError('owner has no reservation')
            if db.execute('SELECT 1 FROM checkpoints WHERE owner = ?', (owner,)).fetchone():
                raise ValueError('owner already used')
            db.execute('INSERT INTO checkpoints VALUES (?, ?, ?, ?, ?, ?, ?, ?)', (operation, attempt, deadline, 'starting', owner, lease, info.st_dev, info.st_ino))
        persisted = True
        supervisor = Supervisor(fd, live_fd)
        live_fd = None
        with transaction(database) as db:
            db.execute("UPDATE checkpoints SET state = 'running' WHERE operation = ? AND state = 'starting'", (operation,))
        return supervisor
    except BaseException:
        if supervisor is not None:
            supervisor.close()
        if live_fd is not None:
            os.close(live_fd)
        if not persisted:
            os.unlink(lease)
            os.unlink(live)
        raise
    finally:
        os.close(fd)


def _alive(lease):
    fd = os.open(lease + '.live', os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0))
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return False
    except BlockingIOError:
        return True
    finally:
        os.close(fd)


def accept(database, operation, attempt, permitted):
    rejection = None
    with transaction(database) as db:
        row = db.execute('SELECT attempt, deadline, state, lease FROM checkpoints WHERE operation = ?', (operation,)).fetchone()
        if row is None:
            raise ValueError('unknown checkpoint')
        if row[0] != attempt or row[2] != 'running':
            rejection = 'stale'
        elif permitted is not True:
            rejection = 'denied'
        elif time.time() >= row[1]:
            rejection = 'expired'
        if rejection is None and not _alive(row[3]):
            rejection = 'stale'
        if rejection:
            db.execute('INSERT INTO checkpoint_events VALUES (?, ?)', (operation, rejection))
            if rejection in ('denied', 'expired'):
                db.execute('UPDATE checkpoints SET state = ? WHERE operation = ?', (rejection, operation))
        else:
            db.execute('SAVEPOINT apply_reply')
            journal._apply(db, operation)
            if time.time() >= row[1]:
                rejection = 'expired'
            elif not _alive(row[3]):
                rejection = 'stale'
            if rejection:
                db.execute('ROLLBACK TO apply_reply')
                db.execute('RELEASE apply_reply')
                if rejection == 'expired':
                    db.execute("UPDATE checkpoints SET state = 'expired' WHERE operation = ?", (operation,))
                db.execute('INSERT INTO checkpoint_events VALUES (?, ?)', (operation, rejection))
            else:
                db.execute('RELEASE apply_reply')
                db.execute("UPDATE checkpoints SET state = 'applied' WHERE operation = ?", (operation,))
                db.execute("INSERT INTO checkpoint_events VALUES (?, 'applied')", (operation,))
    if rejection:
        raise PermissionError(rejection)
    return 'applied'


def finish(database, operation, attempt, owner, outcome, supervisor=None):
    if outcome not in ('cancelled', 'failed', 'revoked', 'expired', 'applied', 'denied'):
        raise ValueError('invalid outcome')
    with transaction(database) as db:
        row = db.execute('SELECT attempt, state, owner, deadline, device, inode FROM checkpoints WHERE operation = ?', (operation,)).fetchone()
        if row is None or row[0] != attempt or row[2] != owner:
            raise PermissionError('attempt or owner mismatch')
        if supervisor is not None and (type(supervisor) is not Supervisor or supervisor.identity != (row[4], row[5])):
            raise ValueError('supervisor lease mismatch')
        state = row[1]
        if state in ('running', 'starting') and outcome in ('cancelled', 'failed', 'revoked', 'expired'):
            if outcome == 'expired' and time.time() < row[3]:
                raise ValueError('not expired')
            db.execute('UPDATE checkpoints SET state = ? WHERE operation = ?', (outcome, operation))
            db.execute('INSERT INTO checkpoint_events VALUES (?, ?)', (operation, outcome))
        elif state != outcome:
            raise ValueError('outcome does not match checkpoint')
    if supervisor is not None:
        supervisor.close()
    cleanup(database, operation, attempt, owner)


def cleanup(database, operation, attempt, owner):
    """Release reservations only while holding an exclusive lease."""
    with transaction(database) as db:
        row = db.execute('SELECT attempt, state, owner, lease, device, inode FROM checkpoints WHERE operation = ?', (operation,)).fetchone()
        if row is None or row[0] != attempt or row[2] != owner:
            raise PermissionError('attempt or owner mismatch')
        if row[1] == 'cleaned':
            return
        if row[1] in ('running', 'starting'):
            raise ValueError('operation still running')
        fd = os.open(row[3], os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0))
        try:
            info = os.fstat(fd)
            if (info.st_dev, info.st_ino) != (row[4], row[5]):
                raise RuntimeError('lease replaced')
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            db.execute('DELETE FROM reservations WHERE owner = ?', (owner,))
            db.execute("UPDATE checkpoints SET state = 'cleaned' WHERE operation = ?", (operation,))
            db.execute("INSERT INTO checkpoint_events VALUES (?, 'cleaned')", (operation,))
        finally:
            os.close(fd)


def diagnostics(database, operation):
    with transaction(database) as db:
        return [r[0] for r in db.execute('SELECT event FROM checkpoint_events WHERE operation = ? ORDER BY rowid', (operation,))]
