class Store:
    """Durable key-value store. Every call is one atomic step. Values are JSON data."""

    def __init__(self):
        self._data = {}

    def get(self, key, default=None):
        return self._data.get(key, default)

    def put(self, key, value):
        self._data[key] = value

    def delete(self, key):
        self._data.pop(key, None)

    def keys(self, prefix=''):
        return sorted(k for k in self._data if k.startswith(prefix))
