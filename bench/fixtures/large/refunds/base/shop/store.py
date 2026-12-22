class Store:
    def __init__(self):
        self._orders = {}

    def add(self, order):
        if order.id in self._orders:
            raise ValueError('duplicate order')
        self._orders[order.id] = order

    def get(self, order_id):
        return self._orders[order_id]

    def all(self):
        return sorted(self._orders.values(), key=lambda o: o.id)
