from decimal import ROUND_HALF_UP, Decimal


def discount(net, voucher):
    """Return the discount in cents."""
    if not voucher:
        return 0
    if 'percent' in voucher:
        off = Decimal(net) * Decimal(str(voucher['percent'])) / 100
    else:
        off = Decimal(str(voucher['euros'])) * 100
    return min(net, int(off.quantize(Decimal(1), ROUND_HALF_UP)))
