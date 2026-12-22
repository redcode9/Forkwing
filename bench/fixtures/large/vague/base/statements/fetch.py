def bookings(bank, account_id):
    """Return all bookings of an account."""
    found = []
    for number in range(bank.count(account_id) // bank.PAGE or 1):
        found.extend(bank.page(account_id, number))
    return found
