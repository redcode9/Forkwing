"""Figures for the monthly meeting."""

from datetime import date, timedelta
from statistics import fmean

from observations import chronological


def mean_temperature(log):
    values = [item.celsius for item in log]
    return fmean(values) if values else None


def total_rain(log):
    return sum(item.rain for item in log)


def wet_days(log, threshold=0):
    if threshold < 0:
        raise ValueError("Negative threshold")
    return sum(item.rain > threshold for item in log)


def frosts(log):
    return [
        item.day for item in chronological(log)
        if item.celsius < 0
    ]


def windiest(log):
    return max(
        chronological(log),
        key=lambda item: item.wind,
        default=None,
    )


def summary(log):
    log = list(log)
    peak = windiest(log)
    return {
        "days": len(log),
        "mean": mean_temperature(log),
        "rain": total_rain(log),
        "wet_days": wet_days(log),
        "frosts": len(frosts(log)),
        "peak_wind": peak.wind if peak else None,
    }


def dry_spell(log):
    previous = None
    best = run = 0
    for item in chronological(log):
        day = date.fromisoformat(item.day)
        if previous is None or day - previous != timedelta(days=1):
            run = 0
        run = run + 1 if item.rain == 0 else 0
        best = max(best, run)
        previous = day
    return best


def rain_by_month(log):
    totals = {}
    for item in log:
        month = item.day[:7]
        totals[month] = totals.get(month, 0) + item.rain
    return totals
