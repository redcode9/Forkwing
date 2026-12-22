def queue_digest(queue, user):
    queue.append(dict(kind='digest', user=user['name'], workspace=user['workspace']))


def run(queue, store, send):
    """Send every queued digest once."""
    while queue:
        job = queue.pop(0)
        send(job['user'], [n['text'] for n in store.within(job.get('workspace', 'main'))])
