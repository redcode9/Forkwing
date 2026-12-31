"""End-of-shift reconciliation."""
import hire
import receipts
import stations


def stock_summary(snapshot):
    return {
        "available": stations.bikes_available(snapshot),
        "empty": stations.empty_stations(snapshot),
        "returns": stations.accepting_returns(snapshot),
    }


def rental_summary(hires, rate):
    trips = list(hires)
    return {
        "count": len(trips),
        "minutes": hire.total_minutes(trips),
        "revenue": sum(hire.time_charge(a, b, rate) for a, b in trips),
    }


def uncollected(records):
    """Yield the identifier and remaining balance for open receipts."""
    for identifier, start, end, rate, deposit in records:
        receipt = receipts.close_hire(start, end, rate, deposit)
        if receipt["due"]:
            yield identifier, receipt["due"]


def overdue_bikes(checkouts, now, limit):
    return sorted(
        bike for bike, start in checkouts.items()
        if hire.is_overdue(start, now, limit)
    )
