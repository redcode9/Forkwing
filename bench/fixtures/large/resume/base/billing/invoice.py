from .discounts import discount
from .tax import tax


def total(lines, voucher=None):
    """Each line is dict(name, quantity, unit_cents)."""
    amounts = [line['quantity'] * line['unit_cents'] for line in lines]
    off = discount(sum(amounts), voucher)
    net = sum(amounts) - off
    vat = tax(amounts) if not off else tax([net])
    return dict(net=net, tax=vat, total=net + vat)
