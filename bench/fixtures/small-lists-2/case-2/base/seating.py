"""Set out chairs for the singers who have arrived."""

from register import marked
from roster import sections


def rows(singers, width):
    if width < 1:
        raise ValueError("A row needs a seat")
    return [
        singers[i:i + width]
        for i in range(0, len(singers), width)
    ]


def plan(session, width):
    voices = sections(marked(session, "present"))
    return {
        part: rows(people, width)
        for part, people in voices.items()
        if people
    }


def chair_count(session, width):
    """The hall supplies full rows of linked chairs."""
    layout = plan(session, width)
    return sum(len(group) * width for group in layout.values())


def seat_labels(session, width):
    labels = []
    for part, group in plan(session, width).items():
        for index, row in enumerate(group, start=1):
            for seat, singer in enumerate(row, start=1):
                labels.append((part, index, seat, singer.name))
    return labels
