import json


class Notes:
    def __init__(self):
        self._items = {}
        self._next = 1

    def add(self, text, author, workspace):
        note = dict(id=self._next, text=text, author=author, workspace=workspace)
        self._items[note['id']] = note
        self._next += 1
        return note

    def get(self, note_id, workspace=None):
        """Pass the workspace unless a share link gives access."""
        note = self._items.get(note_id)
        if note is None or workspace is not None and note['workspace'] != workspace:
            raise KeyError(f'no note {note_id}')
        return note

    def edit(self, note_id, text):
        self.get(note_id)['text'] = text

    def delete(self, note_id):
        self.get(note_id)
        del self._items[note_id]

    def all(self):
        return list(self._items.values())

    def within(self, workspace):
        return [n for n in self.all() if n['workspace'] == workspace]

    def dump(self):
        return json.dumps(dict(next=self._next, items=self.all()))

    @classmethod
    def load(cls, text):
        data = json.loads(text)
        notes = cls()
        notes._next = data['next']
        notes._items = {n['id']: dict(n, workspace=n.get('workspace', 'main')) for n in data['items']}
        return notes
