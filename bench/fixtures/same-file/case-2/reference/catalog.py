"""Index and search the branch's copy records."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Book:
    title: str
    shelf: str
    available: bool = True


def lookup(catalog, barcode):
    """Look up a copy scanned at the desk."""
    return catalog[barcode]


def scan_title(catalog, barcode):
    try:
        return lookup(catalog, barcode).title
    except KeyError:
        return "Unknown copy"


def index(copies):
    result = {}
    for barcode, copy in copies:
        if barcode in result:
            raise ValueError("Duplicate barcode")
        result[barcode] = copy
    return result


def search(catalog, phrase):
    query = phrase.strip().casefold()
    return sorted(
        code for code, book in catalog.items()
        if query in book.title.casefold()
    )


def available_on(catalog, shelf):
    return sorted(
        book.title for book in catalog.values()
        if book.available and book.shelf == shelf
    )


def shelf_counts(catalog):
    counts = {}
    for book in catalog.values():
        counts[book.shelf] = counts.get(book.shelf, 0) + 1
    return counts


def pull_list(catalog, barcodes):
    """Titles to fetch, in request order."""
    titles = []
    for barcode in barcodes:
        try:
            book = lookup(catalog, barcode)
        except KeyError:
            continue
        if book.available:
            titles.append(book.title)
    return titles
