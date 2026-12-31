# Market notebook

Compare shelf prices collected on neighborhood shopping trips. Each Quote
covers one unit and records the shop, integer cents and observation date.
A list can include several observations from the same shop.

Use history.read_quotes on a CSV stream with item, shop, cents and day
columns. The weekly flyer uses a date cutoff supplied by the shopper.

Run the test suite from this directory with `python3.11 -m unittest`.
