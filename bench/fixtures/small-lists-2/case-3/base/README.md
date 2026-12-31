# Potting Bench

Plan propagation trays for a small nursery. Coordinates start at (1, 1)
at the upper left and run across each row before moving down. A cell
holds a single crop or is empty. Crop names are case sensitive.

Make a tray with `trays.Tray(rows, columns)`. Use `plant(row, column, crop)`
on the tray to fill a cell. `lift(row, column)` removes and returns the crop.
The sowing list, printed labels and plain text layout all follow row order.
The layout prints an empty cell as a dot and a planted cell as the first
three letters of its crop in uppercase.

Save a snapshot with `storage.dump(tray)`. The first line holds the size.
Each following CSV record gives row, column and crop for one occupied cell.

## Running the tests

From this directory run `python3.11 -m unittest discover`. Only the Python 3.11 standard library is needed.
