def euros(cents):
    sign, cents = '-' if cents < 0 else '', abs(cents)
    return f'{sign}{cents // 100}.{cents % 100:02}'


def render(statement):
    lines = [f"Opening {euros(statement['opening'])}"]
    lines += [f"{b['when']:%d.%m.} {b['kind']} {euros(b['cents'])}" for b in statement['entries']]
    return '\n'.join([*lines, f"Closing {euros(statement['closing'])}"])
