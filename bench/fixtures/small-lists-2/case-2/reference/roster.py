"""The choir's membership list."""

from dataclasses import dataclass

PARTS = ("soprano", "alto", "tenor", "bass")


@dataclass(frozen=True)
class Singer:
    name: str
    part: str

    def __post_init__(self):
        if not self.name.strip():
            raise ValueError("Missing name")
        if self.part not in PARTS:
            raise ValueError("Unknown voice")


def by_name(singers):
    result = {}
    for singer in singers:
        if singer.name in result:
            raise ValueError("Duplicate name")
        result[singer.name] = singer
    return result


def names(singers, part=None):
    """Alphabetical list for paper reports."""
    return sorted(s.name for s in singers if part is None or s.part == part)


def sections(singers):
    grouped = {part: [] for part in PARTS}
    for singer in singers:
        grouped[singer.part].append(singer)
    return grouped


def read_roster(lines):
    """Read name and voice separated by a tab."""
    singers = []
    for line in lines:
        if not line.strip():
            continue
        name, part = line.strip().split("\t")
        singers.append(Singer(name.strip(), part.strip().lower()))
    return singers
