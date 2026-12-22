def daily(store, day):
    """Cancelled orders count as orders but bring no money."""
    orders = [o for o in store.all() if o.day == day]
    paid = [o for o in orders if o.status != 'cancelled']
    gross = sum(o.total_cents for o in paid)
    back = sum(cents for o in store.all() for _, cents, when in o.refunds if when == day)
    return dict(day=day, orders=len(orders), gross_cents=gross, net_cents=gross - back)
