"""CSV interchange with the club's field notebooks."""

import csv
from io import StringIO

from terrain import Point, cumulative


FIELDS = ["name", "x", "y", "altitude"]


def dump(points):
    stream = StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(FIELDS)
    for point in points:
        writer.writerow([point.name, point.x, point.y, point.altitude])
    return stream.getvalue()


def read(text):
    rows = csv.DictReader(StringIO(text.removeprefix("\ufeff")))
    if rows.fieldnames != FIELDS:
        raise ValueError("unexpected columns")
    points = []
    for row in rows:
        points.append(Point(
            row["name"],
            int(row["x"]),
            int(row["y"]),
            int(row["altitude"]),
        ))
    return points


def checkpoints(points):
    return [
        {"name": point.name, "metres": round(offset)}
        for point, offset in zip(points, cumulative(points))
    ]


def export_guide(guide):
    return {name: dump(guide.route(name)) for name in guide.names()}
