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
    needle = " ".join(query.casefold().split())
    return [
        copy for copy in copies
        if needle in " ".join(copy.title.casefold().split())
    ]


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


def sort_title(title):
    text = title.strip().casefold()
    for prefix in ("a ", "an ", "the "):
        if text.startswith(prefix):
            return text[len(prefix):].lstrip()
    return text
