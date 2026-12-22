STAFF = ('support', 'admin')


def _allowed(user, order):
    return user['role'] in STAFF or user['name'] == order.customer


def show_order(store, user, order_id):
    order = store.get(order_id)
    if not _allowed(user, order):
        raise PermissionError('not your order')
    return dict(id=order.id, total_cents=order.total_cents, status=order.status)


def cancel_order(store, user, order_id):
    order = store.get(order_id)
    if not _allowed(user, order):
        raise PermissionError('not your order')
    order.status = 'cancelled'
    return show_order(store, user, order_id)
