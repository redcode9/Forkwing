import secrets


class Links:
    def __init__(self):
        self._tokens = {}

    def make(self, store, note_id):
        store.get(note_id)
        token = secrets.token_urlsafe(12)
        self._tokens[token] = note_id
        return token

    def open(self, store, token):
        return store.get(self._tokens[token])['text']
