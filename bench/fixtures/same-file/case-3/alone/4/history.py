"""Exchange shelf observations with a spreadsheet."""
import csv
from datetime import date

from prices import Quote


def read_quotes(stream):
    result = []
    for row in csv.DictReader(stream):
        result.append(Quote(
            row["item"].strip(),
            row["shop"].strip(),
            int(row["cents"]),
            date.fromisoformat(row["day"]),
        ))
    return result


def write_quotes(stream, records):
    writer = csv.writer(stream)
    writer.writerow(["item", "shop", "cents", "day"])
    for q in records:
        writer.writerow([q.item, q.shop, q.cents, q.day.isoformat()])


def since(records, cutoff):
    return [q for q in records if q.day >= cutoff]


def by_day(records):
    days = {}
    for quote in records:
        days.setdefault(quote.day, []).append(quote)
    return days


def on_day(records, day):
    return [q for q in records if q.day == day]
