"""Prices are integer cents, including the first started half hour."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Rate:
    unlock: int
    half_hour: int
    deposit: int


TARIFFS = {
    "city": Rate(100, 150, 2000),
    "cargo": Rate(250, 300, 5000),
    "junior": Rate(0, 100, 1000),
}


def blocks(minutes):
    if minutes < 1:
        raise ValueError("a ride must have positive duration")
    return (minutes + 29) // 30


def fare(kind, minutes, *, cap=None):
    if cap is not None and cap < 0:
        raise ValueError("negative cap")
    rate = TARIFFS[kind]
    total = rate.unlock + blocks(minutes) * rate.half_hour
    return total if cap is None else min(total, cap)


def hold(kind):
    return TARIFFS[kind].deposit


def breakdown(kind, minutes):
    rate = TARIFFS[kind]
    return {
        "unlock": rate.unlock,
        "riding": rate.half_hour * blocks(minutes),
        "total": fare(kind, minutes),
    }


def money(cents):
    sign = "-" if cents < 0 else ""
    whole, fraction = divmod(abs(cents), 100)
    return f"{sign}${whole}.{fraction:02d}"
