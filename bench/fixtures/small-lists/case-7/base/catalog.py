from dataclasses import dataclass

from policy import PERIODS


@dataclass(frozen=True)
class Copy:
    code: str
    title: str
    author: str
    kind: str = "book"


def register(copies):
    index = {}
    for copy in copies:
        if copy.code in index:
            raise ValueError(copy.code)
        if copy.kind not in PERIODS:
            raise ValueError(copy.kind)
        index[copy.code] = copy
    return index


def search(copies, query):
    needle = query.strip().casefold()
    return [copy for copy in copies if needle in copy.title.casefold()]


def authors(copies):
    return sorted({copy.author for copy in copies})


def shelf(copies, kind):
    matches = [copy for copy in copies if copy.kind == kind]
    return sorted(matches, key=lambda copy: (copy.title, copy.code))


def editions(copies):
    groups = {}
    for copy in copies:
        key = (copy.author, copy.title)
        groups.setdefault(key, []).append(copy.code)
    return groups
