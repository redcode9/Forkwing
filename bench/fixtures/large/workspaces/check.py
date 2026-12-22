import json
from notes import jobs
from notes.api import App, handle
from notes.search import clear
from notes.share import Links
from notes.store import Notes

ANN, BOB = dict(name='ann', workspace='red'), dict(name='bob', workspace='blue')
MAX = dict(name='max', workspace='main')


def app():
    clear()
    a = App(Notes(), Links(), [])
    return a, handle(a, ANN, 'add', text='red plan'), handle(a, BOB, 'add', text='blue plan')


def fails(error, call, *args, **kw):
    try:
        call(*args, **kw)
    except error as found:
        return str(found)
    raise AssertionError('accepted')


def check_ids_stay_unique():
    a, r, b = app()
    assert r != b


def check_other_notes_do_not_exist():
    a, r, b = app()
    for action, more in (('read', {}), ('edit', dict(text='x')), ('delete', {}), ('share', {})):
        assert fails(KeyError, handle, a, ANN, action, id=b, **more).replace(str(b), '#') == \
            fails(KeyError, handle, a, ANN, action, id=999, **more).replace('999', '#'), action
    assert handle(a, BOB, 'read', id=b) == 'blue plan'


def check_list_and_export():
    a, r, b = app()
    assert handle(a, ANN, 'list') == [r] and handle(a, BOB, 'list') == [b]
    text = handle(a, ANN, 'export')
    assert 'red plan' in text and 'blue plan' not in text


def check_search_cache():
    a, r, b = app()
    for _ in range(2):
        assert handle(a, ANN, 'search', query='plan') == [r]
        assert handle(a, BOB, 'search', query='PLAN') == [b]
    handle(a, BOB, 'edit', id=b, text='other')
    assert handle(a, BOB, 'search', query='plan') == [] and handle(a, ANN, 'search', query='plan') == [r]


def check_missing_workspace():
    a, r, b = app()
    token = handle(a, ANN, 'share', id=r)
    calls = [('add', dict(text='x')), ('read', dict(id=r)), ('edit', dict(id=r, text='x')), ('delete', dict(id=r)),
             ('list', {}), ('search', dict(query='plan')), ('share', dict(id=r)), ('open', dict(token=token)),
             ('export', {}), ('digest', {})]
    for user in (dict(name='eve'), dict(name='eve', workspace=''), dict(name='eve', workspace=None)):
        for action, args in calls:
            fails(PermissionError, handle, a, user, action, **args)
    assert not a.queue and handle(a, ANN, 'read', id=r) == 'red plan'


def check_links_cross_workspaces():
    a, r, b = app()
    token = handle(a, ANN, 'share', id=r)
    assert handle(a, BOB, 'open', token=token) == 'red plan'
    handle(a, ANN, 'delete', id=r)
    fails(KeyError, handle, a, BOB, 'open', token=token)


def check_digest():
    a, r, b = app()
    user, sent = dict(ANN), []
    handle(a, user, 'digest')
    user['workspace'] = 'blue'
    jobs.run(a.queue, a.store, lambda *x: sent.append(x))
    assert sent == [('ann', ['red plan'])]


def check_old_queue():
    a, r, b = app()
    handle(a, MAX, 'add', text='old plan')
    sent, queue = [], [dict(kind='digest', user='max')]
    jobs.run(queue, a.store, lambda *x: sent.append(x))
    assert sent == [('max', ['old plan'])]


def check_old_snapshot():
    clear()
    old = json.dumps(dict(next=8, items=[dict(id=7, text='old plan', author='max')]))
    a = App(Notes.load(old), Links(), [])
    assert handle(a, MAX, 'list') == [7] and handle(a, ANN, 'list') == []
    assert json.loads(a.store.dump())['items'][0]['workspace'] == 'main'


def check_new_snapshot():
    a, r, b = app()
    copy = App(Notes.load(a.store.dump()), Links(), [])
    clear()
    assert handle(copy, ANN, 'list') == [r] and handle(copy, ANN, 'add', text='x') not in (r, b)
