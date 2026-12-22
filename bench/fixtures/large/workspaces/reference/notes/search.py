_cache = {}


def search(store, query, workspace):
    """Return the IDs of matching notes. Results are cached until a note changes."""
    word = query.lower()
    key = workspace, word
    if key not in _cache:
        _cache[key] = [n['id'] for n in store.within(workspace) if word in n['text'].lower()]
    return list(_cache[key])


def clear():
    _cache.clear()
