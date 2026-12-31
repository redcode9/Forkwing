"""Plain text for the studio notebook."""

from clock import duration, span
from entries import clients, on_day, total


def line(item):
    elapsed = span(item.start, item.end)
    flag = "" if item.billable else " (internal)"
    return (
        f"{item.start}-{item.end} {item.client}{flag} "
        f"{duration(elapsed)}"
    )


def day_sheet(log, day):
    items = on_day(log, day)
    lines = [day]
    lines.extend(line(item) for item in items)
    lines.append(f"Total {duration(total(items))}")
    return "\n".join(lines)


def by_client(log):
    log = list(log)
    return {
        client: total(item for item in log if item.client == client)
        for client in clients(log)
    }


def by_day(log):
    log = list(log)
    days = sorted({item.day for item in log})
    return {day: total(on_day(log, day)) for day in days}


def summary(log):
    lines = [
        f"{name} {duration(minutes)}"
        for name, minutes in by_client(log).items()
    ]
    return "\n".join(lines)


def breaks(log, day):
    work = on_day(log, day)
    return [
        (a.end, b.start) for a, b in zip(work, work[1:])
        if a.end < b.start
    ]


def busiest_days(log):
    totals = by_day(log)
    peak = max(totals.values(), default=0)
    return [day for day, cost in totals.items() if cost == peak]
