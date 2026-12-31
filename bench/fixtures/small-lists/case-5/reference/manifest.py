"""Summaries sent to the sorting depot."""

import csv
from collections import Counter
from io import StringIO

from labels import tracking_text
from postage import charge


def rows(parcels):
    for parcel in parcels:
        yield (
            tracking_text(parcel.tracking),
            parcel.zone,
            parcel.grams,
            charge(parcel.grams, parcel.zone),
        )


def export(parcels):
    stream = StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["tracking", "zone", "grams", "cents"])
    writer.writerows(rows(parcels))
    return stream.getvalue()


def totals(parcels):
    amounts = Counter()
    for parcel in parcels:
        amounts[parcel.zone] += parcel.cost
    return dict(amounts)


def heaviest(parcels):
    return max(parcels, key=lambda parcel: parcel.grams, default=None)


def destinations(parcels):
    return sorted({parcel.zone for parcel in parcels})


def reconcile(parcels, scans):
    expected = {p.tracking for p in parcels}
    seen = set(scans)
    return {
        "missing": sorted(expected - seen),
        "unexpected": sorted(seen - expected),
    }


def repeats(scans):
    counts = Counter(scans)
    return {code: count for code, count in counts.items() if count > 1}
