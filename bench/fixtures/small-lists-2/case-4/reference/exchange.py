"""CSV interchange for the accountant."""

import csv
from io import StringIO

from entries import Entry, ordered, record

HEADER = ["day", "client", "start", "end", "billable"]


def row(item):
    return [
        item.day,
        item.client,
        item.start,
        item.end,
        "yes" if item.billable else "no",
    ]


def parse_row(fields):
    day, client, start, end, flag = fields
    if flag not in ("yes", "no"):
        raise ValueError("Invalid billing flag")
    return Entry(day, client, start, end, flag == "yes")


def export_csv(log):
    stream = StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(HEADER)
    for item in ordered(log):
        writer.writerow(row(item))
    return stream.getvalue()


def import_csv(text):
    reader = csv.reader(StringIO(text))
    if next(reader, None) != HEADER:
        raise ValueError("Invalid columns")
    log = []
    for fields in reader:
        if fields:
            record(log, parse_row(fields))
    return log
