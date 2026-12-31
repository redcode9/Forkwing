"""A rectangular tray with one-based coordinates."""


class Tray:
    def __init__(self, rows, columns):
        if rows < 1 or columns < 1:
            raise ValueError("Invalid tray size")
        self.rows = rows
        self.columns = columns
        self._crops = {}

    def coordinates(self):
        for row in range(1, self.rows + 1):
            for column in range(1, self.columns + 1):
                yield row, column

    def check(self, row, column):
        if not 1 <= row <= self.rows:
            raise IndexError(row)
        if not 1 <= column <= self.columns:
            raise IndexError(column)

    def at(self, row, column):
        self.check(row, column)
        return self._crops.get((row, column))

    def plant(self, row, column, crop):
        if self.at(row, column) is not None:
            raise ValueError("Space already taken")
        if not crop.strip():
            raise ValueError("Missing crop")
        self._crops[row, column] = crop.strip()

    def lift(self, row, column):
        self.check(row, column)
        return self._crops.pop((row, column), None)

    def occupied(self):
        for row, column in self.coordinates():
            crop = self.at(row, column)
            if crop is not None:
                yield row, column, crop

    def neighbors(self, row, column):
        self.check(row, column)
        return [
            (r, c) for r, c in (
                (row - 1, column), (row, column + 1),
                (row + 1, column), (row, column - 1),
            )
            if 1 <= r <= self.rows and 1 <= c <= self.columns
        ]

    def gaps(self, length):
        if length <= 0:
            raise ValueError("Invalid row length")
        starts = []
        for row in range(1, self.rows + 1):
            run = 0
            for col in range(1, self.columns + 1):
                run = run + 1 if self.at(row, col) is None else 0
                if run >= length:
                    starts.append((row, col - length + 1))
        return starts

    def blanks(self):
        return [
            pos for pos in self.coordinates()
            if self.at(*pos) is None
        ]
