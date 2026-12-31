"""Save and read plain CSV files in date order."""

import csv
from io import StringIO

from observations import Reading, chronological, record

COLUMNS = ["day", "celsius", "rain_mm", "wind_kph"]


def parse(fields):
    day, temp, rain, wind = fields
    return Reading(day, float(temp), float(rain), float(wind))


def load(text):
    stream = StringIO(text)
    reader = csv.reader(stream)
    if next(reader, None) != COLUMNS:
        raise ValueError("Unexpected columns")
    log = []
    for fields in reader:
        if fields:
            record(log, parse(fields))
    return chronological(log)


def dump(log):
    stream = StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(COLUMNS)
    for item in chronological(log):
        writer.writerow([
            item.day,
            item.celsius,
            item.rain,
            item.wind,
        ])
    return stream.getvalue()


def merge(first, second):
    """Combine archives, rejecting any duplicate date."""
    log = load(first)
    for item in load(second):
        record(log, item)
    return dump(log)
