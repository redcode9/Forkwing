from zoneinfo import ZoneInfo

from .balance import opening
from .fetch import bookings
from .period import month as period


def build(bank, account_id, year, month):
    zone = ZoneInfo(bank.zones[account_id])
    start, end = period(year, month, zone)
    everything = bookings(bank, account_id)
    entries = sorted((dict(b, when=b['when'].astimezone(zone)) for b in everything if start <= b['when'] < end),
                     key=lambda b: b['when'])
    first = opening(start, everything)
    return dict(account=account_id, opening=first, entries=entries,
                closing=first + sum(b['cents'] for b in entries))
