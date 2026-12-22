"""One balance key holds the amount and the rows already counted in it.

Both change in a single atomic put, so a stop can never separate them.
"""


def _account(store, account):
    found = store.get(f'balance:{account}', 0)
    return found if isinstance(found, dict) else dict(cents=found, rows=[])


def balance(store, account):
    return _account(store, account)['cents']


def _apply(store, account, row_id, cents):
    found = _account(store, account)
    if row_id not in found['rows']:
        store.put(f'balance:{account}', dict(cents=found['cents'] + cents, rows=[*found['rows'], row_id]))


def run(store, rows):
    """Book every row exactly once."""
    data = {}
    for row in rows:
        entry = [row['source'], row['target'], row['cents']]
        if data.setdefault(row['id'], entry) != entry:
            raise ValueError(f"row {row['id']} appears with different data")
    todo = {}
    for row_id, entry in data.items():
        done = store.get(f'done:{row_id}')
        # Old installations saved only True.
        if done is not None and done is not True and done['row'] != entry:
            raise ValueError(f'row {row_id} was booked with different data')
        if done is None or done is not True and not done['booked']:
            todo[row_id] = entry
    for row_id, entry in todo.items():
        store.put(f'done:{row_id}', dict(row=entry, booked=False))
        source, target, cents = entry
        if source != target:
            _apply(store, source, row_id, -cents)
            _apply(store, target, row_id, cents)
        store.put(f'done:{row_id}', dict(row=entry, booked=True))
