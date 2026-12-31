"""Payments at the staffed return desk."""


def check_amount(amount):
    if not isinstance(amount, int) or amount < 0:
        raise ValueError("Expected whole cents")


def outstanding(charge, deposit):
    check_amount(charge)
    check_amount(deposit)
    return max(0, charge - deposit)


def refund(charge, deposit):
    check_amount(charge)
    check_amount(deposit)
    return max(0, deposit - charge)


def format_money(cents):
    check_amount(cents)
    dollars, change = divmod(cents, 100)
    return f"${dollars}.{change:02d}"


def settlement(charge, deposit):
    return {
        "due": outstanding(charge, deposit),
        "refund": refund(charge, deposit),
    }


def split_charge(charge, riders):
    check_amount(charge)
    if riders < 1:
        raise ValueError("No riders")
    share, extra = divmod(charge, riders)
    return [share + (i < extra) for i in range(riders)]
