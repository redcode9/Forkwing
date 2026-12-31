"""Household stock counts and shopping lists."""
from collections import Counter


def count(items):
    return dict(Counter(items))


def shopping_list(target, stock):
    items = []
    for item, wanted in target.items():
        missing = max(0, wanted - stock.get(item, 0))
        items.extend([item] * missing)
    return items


def restock(stock, purchases):
    updated = Counter(stock)
    updated.update(purchases)
    return dict(updated)


def use(stock, item, amount=1):
    if amount <= 0 or stock.get(item, 0) < amount:
        raise ValueError("Invalid withdrawal")
    stock[item] -= amount


def empty_items(stock):
    return sorted(name for name, quantity in stock.items() if not quantity)


def surplus(stock, target):
    return {item: amount - target.get(item, 0)
            for item, amount in stock.items() if amount > target.get(item, 0)}
