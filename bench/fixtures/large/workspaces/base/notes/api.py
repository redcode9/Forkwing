import csv
import io

from . import jobs
from .search import clear, search


class App:
    def __init__(self, store, links, queue):
        self.store, self.links, self.queue = store, links, queue


def handle(app, user, action, **args):
    store = app.store
    if action == 'add':
        clear()
        return store.add(args['text'], user['name'])['id']
    if action == 'read':
        return store.get(args['id'])['text']
    if action == 'edit':
        clear()
        return store.edit(args['id'], args['text'])
    if action == 'delete':
        clear()
        return store.delete(args['id'])
    if action == 'list':
        return [n['id'] for n in store.all()]
    if action == 'search':
        return search(store, args['query'])
    if action == 'share':
        return app.links.make(store, args['id'])
    if action == 'open':
        return app.links.open(store, args['token'])
    if action == 'export':
        out = io.StringIO()
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow(('id', 'author', 'text'))
        writer.writerows((n['id'], n['author'], n['text']) for n in store.all())
        return out.getvalue()
    if action == 'digest':
        return jobs.queue_digest(app.queue, user)
    raise ValueError('unknown action')
