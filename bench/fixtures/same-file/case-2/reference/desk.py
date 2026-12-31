"""Desk operations on the in-memory copy index."""
from dataclasses import replace

import catalog
import holds
import loans


def checkout(copies, barcode, queue, reader, today):
    book = copies[barcode]
    if not book.available:
        raise ValueError("Already out")
    holds.collect(queue, reader)
    copies[barcode] = replace(book, available=False)
    return loans.due_date(today)


def checkin(copies, barcode, due, today):
    book = copies[barcode]
    if book.available:
        raise ValueError("Already returned")
    copies[barcode] = replace(book, available=True)
    return loans.fine(due, today)


def overdue_titles(copies, due_dates, today):
    return [
        catalog.scan_title(copies, code)
        for code in loans.overdue(due_dates, today)
    ]


def search_slip(copies, phrase):
    for code in catalog.search(copies, phrase):
        yield code, catalog.scan_title(copies, code)
