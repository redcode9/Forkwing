import json
from ledger.book import balance, run
from ledger.store import Store


class Stop(BaseException):
    pass


class Shaky(Store):
    """Stops before or after a chosen call and keeps values as JSON text."""
    left = None

    def _step(self, action):
        if self.left is not None:
            if self.left == 0:
                raise Stop
            self.left -= 1
        return action()

    def get(self, key, default=None):
        found = self._step(lambda: self._data.get(key))
        return default if found is None else json.loads(found)

    def put(self, key, value):
        self._step(lambda: self._data.__setitem__(key, json.dumps(value)))

    def delete(self, key):
        self._step(lambda: self._data.pop(key, None))

    def keys(self, prefix=''):
        return self._step(lambda: sorted(k for k in self._data if k.startswith(prefix)))


def row(i, s, t, c):
    return dict(id=i, source=s, target=t, cents=c)


ROWS = [row('a', 'ann', 'bob', 500), row('b', 'bob', 'cat', 200), row('c', 'ann', 'ann', 70), row('d', 'cat', 'ann', 30)]
END = dict(ann=-470, bob=300, cat=170)


def totals(store):
    store.left = None
    return {a: balance(store, a) for a in END}


def crash_everywhere(rows, end, prepare=lambda s: None, twice=False):
    n = 0
    while n < 400:
        s = Shaky()
        prepare(s)
        s.left, stopped = n, False
        try:
            run(s, rows)
        except Stop:
            stopped = True
        if twice and stopped:
            s.left = n // 2 + 1
            try:
                run(s, rows)
            except Stop:
                pass
        s.left = None
        run(s, rows)
        assert totals(s) == end, n
        if not stopped:
            return
        n += 1
    raise AssertionError('never finished')


def check_plain_run():
    s = Shaky()
    run(s, ROWS)
    run(s, ROWS)
    assert totals(s) == END


def check_one_stop_anywhere():
    crash_everywhere(ROWS, END)


def check_two_stops():
    crash_everywhere(ROWS, END, twice=True)


def check_same_account():
    s = Shaky()
    run(s, [row('x', 'ann', 'ann', 70)])
    assert totals(s)['ann'] == 0


def check_old_balances():
    def old(s):
        s._data.update({'balance:ann': '1000', 'balance:bob': '5'})
    crash_everywhere(ROWS, dict(ann=530, bob=305, cat=170), old)


def check_old_done_marks():
    s = Shaky()
    s._data.update({'balance:ann': '-500', 'balance:bob': '500', 'done:a': 'true'})
    run(s, ROWS)
    assert totals(s) == END


def check_changed_row_books_nothing():
    s = Shaky()
    run(s, ROWS[:1])
    for bad in (row('a', 'ann', 'bob', 501), row('a', 'ann', 'cat', 500)):
        try:
            run(s, [ROWS[1], bad])
        except ValueError:
            pass
        else:
            raise AssertionError('accepted')
    assert totals(s) == dict(ann=-500, bob=500, cat=0)


def check_conflict_inside_one_file():
    s = Shaky()
    try:
        run(s, [ROWS[0], ROWS[1], row('a', 'ann', 'bob', 1)])
    except ValueError:
        assert totals(s) == dict(ann=0, bob=0, cat=0)
    else:
        raise AssertionError('accepted')


def check_stop_then_other_file():
    # The next file has the rows in another order and a new one in front.
    more = [row('e', 'bob', 'ann', 10), *reversed(ROWS)]
    for n in range(200):
        s = Shaky()
        s.left = n
        try:
            run(s, ROWS)
        except Stop:
            pass
        else:
            return
        s.left = None
        run(s, more)
        assert totals(s) == dict(ann=-460, bob=290, cat=170), n
    raise AssertionError('never finished')


def check_balance_is_an_int():
    s = Shaky()
    assert balance(s, 'zoe') == 0
    run(s, ROWS)
    assert type(balance(s, 'ann')) is int
