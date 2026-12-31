"""One waiting list per copy, oldest request first."""


def reserve(queue, reader):
    if reader in queue:
        return False
    queue.append(reader)
    return True


def cancel(queue, reader):
    if reader not in queue:
        return False
    queue.remove(reader)
    return True


def next_reader(queue):
    return queue[0] if queue else None


def can_borrow(queue, reader):
    return not queue or next_reader(queue) == reader


def collect(queue, reader):
    if not can_borrow(queue, reader):
        raise ValueError("Reserved for someone else")
    cancel(queue, reader)


def position(queue, reader):
    try:
        return queue.index(reader) + 1
    except ValueError:
        return None
