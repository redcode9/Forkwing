"""Text for checkout slips and the daily reminder run."""

from policy import due_date, due_soon, fine, late_days


def checkout_line(title, start, kind):
    return f"{title} due {due_date(start, kind)}"


def reminder(loan):
    return f"{loan.code} due {loan.due}"


def late_line(loan, today):
    days = late_days(loan.due, today)
    cents = fine(loan.kind, loan.due, today)
    return f"{loan.code}: {days} days, {cents}c"


def upcoming(loans, today, days):
    return [
        reminder(loan) for loan in loans
        if due_soon(loan.due, today, days)
    ]


def overdue(loans, today):
    return [
        late_line(loan, today) for loan in loans
        if late_days(loan.due, today)
    ]


def slips(desk, member):
    lines = []
    for loan in desk.for_member(member):
        copy = desk.copies[loan.code]
        lines.append(f"{copy.title} / {reminder(loan)}")
    return "\n".join(lines)


def ready(desk):
    messages = {}
    for code in desk.copies:
        if code in desk.active:
            continue
        member = desk.holds.first(code)
        if member is not None:
            messages.setdefault(member, []).append(code)
    return messages


def by_reader(loans):
    groups = {}
    for loan in sorted(loans, key=lambda item: (item.due, item.code)):
        groups.setdefault(loan.member, []).append(loan.code)
    return groups
