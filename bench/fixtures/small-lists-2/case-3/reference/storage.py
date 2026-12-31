"""Exchange tray maps with a spreadsheet."""

import csv
from io import StringIO

from trays import Tray


def write(tray, stream):
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow([tray.rows, tray.columns])
    writer.writerows(tray.occupied())


def read(stream):
    records = csv.reader(stream)
    size = next(records, None)
    if not size or len(size) != 2:
        raise ValueError("Missing dimensions")
    tray = Tray(int(size[0]), int(size[1]))
    for record in records:
        if not record:
            continue
        row, column, crop = record
        tray.plant(int(row), int(column), crop)
    return tray


def dump(tray):
    stream = StringIO()
    write(tray, stream)
    return stream.getvalue()


def load(text):
    return read(StringIO(text))


def duplicate(tray):
    """Create an independent plan for a second tray."""
    return load(dump(tray))


def rotated(tray):
    result = Tray(tray.columns, tray.rows)
    for row, column, crop in tray.occupied():
        result.plant(column, tray.rows - row + 1, crop)
    return result
