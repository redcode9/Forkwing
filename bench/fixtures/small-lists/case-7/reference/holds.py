"""A hold queue belongs to one physical copy."""


class Holds:
    def __init__(self):
        self.lines = {}

    def waiting(self, code):
        return list(self.lines.get(code, []))

    def request(self, code, member):
        line = self.lines.setdefault(code, [])
        if member not in line:
            line.append(member)
        return line.index(member) + 1

    def first(self, code):
        line = self.lines.get(code, [])
        return line[0] if line else None

    def cancel(self, code, member):
        line = self.lines.get(code, [])
        if member not in line:
            return False
        line.remove(member)
        if not line:
            del self.lines[code]
        return True

    def permits(self, code, member):
        return self.first(code) in (None, member)

    def requests_for(self, member):
        return sorted(
            code for code, line in self.lines.items()
            if member in line
        )

    def defer(self, code, member):
        line = self.lines.get(code, [])
        if member not in line:
            return False
        index = line.index(member)
        if index + 1 == len(line):
            return False
        line[index], line[index + 1] = line[index + 1], line[index]
        return True

    def cancel_all(self, member):
        codes = self.requests_for(member)
        for code in codes:
            self.cancel(code, member)
        return codes
