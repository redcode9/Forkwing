def bookings(bank, account_id):
    """Return all bookings of an account."""
    found, number = [], 0
    while page := bank.page(account_id, number):
        found.extend(page)
        number += 1
    return found
