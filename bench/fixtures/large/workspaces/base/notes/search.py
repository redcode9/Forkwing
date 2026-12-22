_cache = {}


def search(store, query):
    """Return the IDs of matching notes. Results are cached until a note changes."""
    key = query.lower()
    if key not in _cache:
        _cache[key] = [n['id'] for n in store.all() if key in n['text'].lower()]
    return list(_cache[key])


def clear():
    _cache.clear()
