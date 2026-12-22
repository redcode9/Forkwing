import re


def euros(cents):
    return f'{cents / 100:.2f}'


def cents(text):
    if not re.fullmatch(r'\d+(\.\d{1,2})?', text):
        raise ValueError('expected an amount such as 19.99')
    whole, _, part = text.partition('.')
    return int(whole) * 100 + int(part.ljust(2, '0'))
