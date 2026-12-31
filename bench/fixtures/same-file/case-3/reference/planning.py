"""Plan stops on a shopping trip."""
import pantry
import prices


def unknown_items(records, items):
    return sorted(item for item in set(items) if not prices.shops(records, item))


def one_stop(records, items):
    options = [set(prices.shops(records, item)) for item in items]
    if not options:
        return []
    return sorted(set.intersection(*options))


def shopping_stops(records, target, stock):
    needed = pantry.shopping_list(target, stock)
    return one_stop(records, needed)


def typical_budget(records, items):
    estimate = 0
    for item in items:
        cents = prices.typical_price(records, item)
        if cents is None:
            return None
        estimate += cents
    return estimate


def selections(records, shop, items):
    local = prices.at_shop(records, shop)
    return {item: prices.price_range(local, item) for item in set(items)}


def minimum_budget(records, target, stock):
    items = pantry.shopping_list(target, stock)
    return prices.basket_cost(records, items)
