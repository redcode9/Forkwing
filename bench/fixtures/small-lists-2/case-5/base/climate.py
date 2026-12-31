"""Figures for the monthly meeting."""

from statistics import fmean

from observations import chronological


def mean_temperature(log):
    values = [item.celsius for item in log]
    return fmean(values) if values else None


def total_rain(log):
    return sum(item.rain for item in log)


def wet_days(log):
    return sum(item.rain > 0 for item in log)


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
