"""Domestic parcels. Weights in grams, prices in cents."""

from math import ceil


ZONES = {"local": 300, "regional": 450, "remote": 700}
STEP = 500
EXTRA = 85


def units(grams):
    if grams <= 0:
        raise ValueError("empty parcel")
    return ceil(grams / STEP)


def charge(grams, zone, *, signed=False):
    standard = ZONES[zone] + (units(grams) - 1) * EXTRA
    return standard + (125 if signed else 0)


def weight_band(grams):
    top = units(grams) * STEP
    return top - STEP + 1, top


def headroom(grams):
    return weight_band(grams)[1] - grams


def quote_all(grams):
    return {zone: charge(grams, zone) for zone in ZONES}


def combined_saving(weights, zone):
    weights = list(weights)
    if not weights:
        return 0
    separate = sum(charge(weight, zone) for weight in weights)
    return separate - charge(sum(weights), zone)


def billable(grams, length, width, height):
    if min(grams, length, width, height) <= 0:
        raise ValueError("invalid parcel measurements")
    return max(grams, ceil(length * width * height / 5))
