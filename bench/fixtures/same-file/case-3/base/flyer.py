"""Printable market comparisons."""
import history
import prices


def money(cents):
    whole, part = divmod(cents, 100)
    return f"{whole}.{part:02d}"


def quote_line(quote):
    return f"{quote.shop} | {money(quote.cents)} | {quote.day:%d %b}"


def item_lines(records, item):
    return [quote_line(q) for q in prices.offers(records, item)]


def weekly(records, cutoff):
    recent = history.since(records, cutoff)
    for item in sorted({q.item for q in recent}):
        yield item.upper()
        yield from item_lines(recent, item)


def spread_line(records, item):
    spread = prices.price_range(records, item)
    if spread is None:
        return f"{item}: no quotes"
    low, high = spread
    return f"{item}: {money(low)} to {money(high)}"
