import csv
import io

from . import jobs
from .search import clear, search


class App:
    def __init__(self, store, links, queue):
        self.store, self.links, self.queue = store, links, queue


def handle(app, user, action, **args):
    store, workspace = app.store, user.get('workspace')
    if not workspace:
        raise PermissionError('user has no workspace')
    if action in ('read', 'edit', 'delete', 'share'):
        store.get(args['id'], workspace)
    if action == 'add':
        clear()
        return store.add(args['text'], user['name'], workspace)['id']
    if action == 'read':
        return store.get(args['id'])['text']
    if action == 'edit':
        clear()
        return store.edit(args['id'], args['text'])
    if action == 'delete':
        clear()
        return store.delete(args['id'])
    if action == 'list':
        return [n['id'] for n in store.within(workspace)]
    if action == 'search':
        return search(store, args['query'], workspace)
    if action == 'share':
        return app.links.make(store, args['id'])
    if action == 'open':
        return app.links.open(store, args['token'])
    if action == 'export':
        out = io.StringIO()
        writer = csv.writer(out, lineterminator='\n')
        writer.writerow(('id', 'author', 'text'))
        writer.writerows((n['id'], n['author'], n['text']) for n in store.within(workspace))
        return out.getvalue()
    if action == 'digest':
        return jobs.queue_digest(app.queue, user)
    raise ValueError('unknown action')
