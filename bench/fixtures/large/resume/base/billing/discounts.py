def discount(net, voucher):
    """Return the discount in cents."""
    if not voucher:
        return 0
    if 'percent' in voucher:
        return (net * voucher['percent'] + 50) // 100
    return min(net, voucher['euros'])
