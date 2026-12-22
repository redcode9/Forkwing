from .balance import opening
from .fetch import bookings
from .period import month as period

KINDS = ('card', 'transfer', 'cash')


def build(bank, account_id, year, month):
    start, end = period(year, month)
    everything = bookings(bank, account_id)
    entries = [b for b in everything if start <= b['when'] < end and b['kind'] in KINDS]
    first = opening(bank, account_id, start, everything)
    return dict(account=account_id, opening=first, entries=entries,
                closing=first + sum(b['cents'] for b in entries))
