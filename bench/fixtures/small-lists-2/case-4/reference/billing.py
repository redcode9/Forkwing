"""Invoice amounts in cents."""

from clock import span
from entries import clients, ordered, total


def charge(minutes, hourly_rate):
    if minutes < 0 or hourly_rate < 0:
        raise ValueError("Negative invoice input")
    return (minutes * hourly_rate + 30) // 60


def work_for(log, client):
    return ordered(
        item for item in log
        if item.billable and item.client == client
    )


def invoice(log, client, hourly_rate):
    work = work_for(log, client)
    minutes = total(work)
    return {
        "client": client,
        "minutes": minutes,
        "cents": charge(minutes, hourly_rate),
    }


def breakdown(log, client):
    """Line items show time. Rounding happens on the invoice."""
    return [
        (item.day, item.start, span(item.start, item.end))
        for item in work_for(log, client)
    ]


def invoices(log, rates):
    log = list(log)
    return [
        invoice(log, client, rates[client])
        for client in clients(log)
        if work_for(log, client)
    ]


def revenue(log, rates):
    return sum(bill["cents"] for bill in invoices(log, rates))


def balance(log, client, hourly_rate, paid):
    if paid < 0:
        raise ValueError("Negative deposit")
    return invoice(log, client, hourly_rate)["cents"] - paid
