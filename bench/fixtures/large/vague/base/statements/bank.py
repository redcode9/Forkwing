class Bank:
    """In-memory stand-in for the bank service. Do not change its interface."""
    PAGE = 50

    def __init__(self):
        self.zones, self._bookings = {}, []

    def book(self, account_id, when, cents, kind='card'):
        """`when` is an aware UTC datetime."""
        self._bookings.append(dict(account=account_id, when=when, cents=cents, kind=kind))

    def page(self, account_id, number):
        """Return page `number`, starting at 0, in the order of booking."""
        mine = [b for b in self._bookings if b['account'] == account_id]
        return [dict(b) for b in mine[number * self.PAGE:(number + 1) * self.PAGE]]

    def count(self, account_id):
        return sum(b['account'] == account_id for b in self._bookings)
