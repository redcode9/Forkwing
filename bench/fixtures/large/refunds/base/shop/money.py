def euros(cents):
    return f'{cents / 100:.2f}'


def cents(text):
    return int(float(text) * 100)
