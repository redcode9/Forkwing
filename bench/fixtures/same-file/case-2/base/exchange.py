"""Import copies and export a shelf audit."""
import csv

import catalog


def read_copies(stream):
    rows = csv.DictReader(stream)
    copies = []
    for row in rows:
        code = row["barcode"].strip()
        if not code:
            raise ValueError("Missing barcode")
        book = catalog.Book(
            row["title"].strip(),
            row["shelf"].strip(),
            row["status"] == "in",
        )
        copies.append((code, book))
    return catalog.index(copies)


def write_audit(stream, copies):
    writer = csv.writer(stream)
    writer.writerow(["shelf", "copies", "on hand"])
    for shelf, count in sorted(catalog.shelf_counts(copies).items()):
        available = catalog.available_on(copies, shelf)
        writer.writerow([shelf, count, len(available)])
