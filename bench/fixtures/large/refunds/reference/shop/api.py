STAFF = ('support', 'admin')


def _allowed(user, order):
    return user['role'] in STAFF or user['name'] == order.customer


def show_order(store, user, order_id):
    order = store.get(order_id)
    if not _allowed(user, order):
        raise PermissionError('not your order')
    return dict(id=order.id, total_cents=order.total_cents, status=order.status, refunded_cents=order.refunded_cents)


def cancel_order(store, user, order_id):
    order = store.get(order_id)
    if not _allowed(user, order):
        raise PermissionError('not your order')
    if order.refunds:
        raise ValueError('order has refunds')
    order.status = 'cancelled'
    return show_order(store, user, order_id)


def refund_order(store, user, order_id, amount_cents, key, day):
    if user['role'] not in STAFF:
        raise PermissionError('only staff can refund')
    order = store.get(order_id)
    if type(amount_cents) is not int or amount_cents <= 0:
        raise ValueError('refund must be a positive number of cents')
    for other in store.all():
        for used, cents, _ in other.refunds:
            if used == key:
                if other is order and cents == amount_cents:
                    return show_order(store, user, order_id)
                raise ValueError('key already used for another refund')
    if order.status == 'cancelled' or order.refunded_cents + amount_cents > order.total_cents:
        raise ValueError('refund not possible')
    order.refunds.append((key, amount_cents, day))
    order.status = 'refunded' if order.refunded_cents == order.total_cents else 'partly refunded'
    return show_order(store, user, order_id)
