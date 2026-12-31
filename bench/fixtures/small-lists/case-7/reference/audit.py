"""Daily circulation reports."""

from collections import Counter
from datetime import date, timedelta

from policy import balance, late_days


def counts(loans):
    return dict(Counter(loan.kind for loan in loans))


def debtors(desk, today):
    members = {loan.member for loan in desk.active.values()}
    result = {}
    for member in sorted(members):
        amount = balance(desk.for_member(member), today)
        if amount:
            result[member] = amount
    return result


def oldest(loans):
    return min(loans, key=lambda loan: loan.due, default=None)


def late_codes(loans, today):
    return sorted(
        loan.code for loan in loans
        if late_days(loan.due, today) > 0
    )


def inventory(desk):
    return {
        "copies": len(desk.copies),
        "on_loan": len(desk.active),
        "waiting": sum(len(desk.holds.waiting(code)) for code in desk.copies),
    }


def due_counts(loans, start, days):
    if days < 0:
        raise ValueError("negative window")
    first = date.fromisoformat(start)
    counts = Counter(loan.due for loan in loans)
    dates = ((first + timedelta(days=i)).isoformat() for i in range(days))
    return {day: counts[day] for day in dates}
