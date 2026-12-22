from datetime import datetime, timezone
from statements import balance
from statements.bank import Bank
from statements.build import build
from statements.text import render


def at(*args):
    return datetime(*args, tzinfo=timezone.utc)


def bank(zone='UTC', account=1):
    b = Bank()
    b.zones[account] = zone
    return b


def check_simple_month():
    b = bank(account=101)
    b.book(101, at(2026, 1, 5), 10000)
    b.book(101, at(2026, 2, 5), 2550)
    f = build(b, 101, 2026, 2)
    assert (f['opening'], f['closing'], len(f['entries'])) == (10000, 12550, 1)


def check_time_zone():
    b = bank('America/New_York', 102)
    b.book(102, at(2026, 2, 1, 2), -500)
    b.book(102, at(2026, 3, 1, 4, 59), -700)
    assert [e['cents'] for e in build(b, 102, 2026, 1)['entries']] == [-500]
    f = build(b, 102, 2026, 2)
    assert (f['opening'], [e['cents'] for e in f['entries']]) == (-500, [-700])


def check_all_pages():
    for n in (49, 50, 51, 100, 101):
        b = bank(account=200 + n)
        for i in range(n):
            b.book(200 + n, at(2026, 1, 1 + i % 28), 1)
        assert build(b, 200 + n, 2026, 1)['closing'] == n, n


def check_year():
    b = bank(account=103)
    b.book(103, at(2025, 1, 5), 100)
    b.book(103, at(2025, 6, 5), 900)
    assert build(b, 103, 2025, 3)['opening'] == 100
    assert build(b, 103, 2026, 3)['opening'] == 1000


def check_late_booking():
    b = bank(account=104)
    b.book(104, at(2026, 1, 5), 100)
    assert build(b, 104, 2026, 2)['opening'] == 100
    b.book(104, at(2026, 1, 9), 50)
    assert build(b, 104, 2026, 2)['opening'] == 150



def check_refunds_and_fees():
    b = bank(account=106)
    for kind, cents in (('card', -1000), ('refund', 400), ('fee', -50)):
        b.book(106, at(2026, 1, 5), cents, kind)
    f = build(b, 106, 2026, 1)
    assert (len(f['entries']), f['closing']) == (3, -650)


def check_oldest_first():
    b = bank(account=107)
    b.book(107, at(2026, 1, 9), 2)
    b.book(107, at(2026, 1, 5), 1)
    assert [e['cents'] for e in build(b, 107, 2026, 1)['entries']] == [1, 2]


def check_negative_text():
    b = bank(account=108)
    b.book(108, at(2026, 1, 5), -50)
    b.book(108, at(2026, 1, 6), -1205)
    text = render(build(b, 108, 2026, 1))
    assert '-0.50' in text and '-12.05' in text and 'Closing -12.55' in text
