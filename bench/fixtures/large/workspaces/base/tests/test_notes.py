import unittest

from notes import jobs
from notes.api import App, handle
from notes.search import clear
from notes.share import Links
from notes.store import Notes

ANN = dict(name='ann')


class NotesTests(unittest.TestCase):
    def setUp(self):
        clear()
        self.app = App(Notes(), Links(), [])
        self.id = handle(self.app, ANN, 'add', text='Buy milk')

    def test_edit_and_search(self):
        self.assertEqual(handle(self.app, ANN, 'search', query='milk'), [self.id])
        handle(self.app, ANN, 'edit', id=self.id, text='Buy bread')
        self.assertEqual(handle(self.app, ANN, 'search', query='milk'), [])

    def test_share(self):
        token = handle(self.app, ANN, 'share', id=self.id)
        self.assertEqual(handle(self.app, ANN, 'open', token=token), 'Buy milk')

    def test_digest(self):
        sent = []
        handle(self.app, ANN, 'digest')
        jobs.run(self.app.queue, self.app.store, lambda *a: sent.append(a))
        self.assertEqual(sent, [('ann', ['Buy milk'])])

    def test_dump_and_load(self):
        copy = Notes.load(self.app.store.dump())
        self.assertEqual(copy.get(self.id)['text'], 'Buy milk')


if __name__ == '__main__':
    unittest.main()
