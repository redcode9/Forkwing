def daily(store, day):
    """Cancelled orders count as orders but bring no money."""
    orders = [o for o in store.all() if o.day == day]
    paid = [o for o in orders if o.status == 'paid']
    gross = sum(o.total_cents for o in paid)
    return dict(day=day, orders=len(orders), gross_cents=gross, net_cents=gross)
