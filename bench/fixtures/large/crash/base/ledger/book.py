def balance(store, account):
    return store.get(f'balance:{account}', 0)


def run(store, rows):
    """Book every row that was not booked before."""
    for row in rows:
        if store.get(f"done:{row['id']}"):
            continue
        store.put(f"balance:{row['source']}", balance(store, row['source']) - row['cents'])
        store.put(f"balance:{row['target']}", balance(store, row['target']) + row['cents'])
        store.put(f"done:{row['id']}", True)
