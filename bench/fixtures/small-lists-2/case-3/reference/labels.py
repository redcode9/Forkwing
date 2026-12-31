"""Text for stakes and tray diagrams."""


def code(crop, width=3):
    if width < 1:
        raise ValueError("Invalid stake width")
    if crop is None:
        return "."
    return crop[:width].upper()


def position(row, column):
    return f"R{row}C{column}"


def stake(row, column, crop):
    return f"{position(row, column)} {code(crop)}"


def labels(tray):
    return [
        stake(row, column, crop)
        for row, column, crop in tray.occupied()
    ]


def diagram(tray):
    lines = []
    for row in range(1, tray.rows + 1):
        cells = [
            code(tray.at(row, col))
            for col in range(1, tray.columns + 1)
        ]
        lines.append(" ".join(cells))
    return "\n".join(lines)


def key(tray):
    """List each printed abbreviation alongside its full name."""
    crops = {crop for _, _, crop in tray.occupied()}
    return [(code(crop), crop) for crop in sorted(crops)]
