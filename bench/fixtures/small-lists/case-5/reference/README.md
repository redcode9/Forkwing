# Post room

At the packing bench choose a carton by content weight. Its tare counts towards postage.
Local, regional and remote start at 300, 450 and 700 cents respectively for up to 500 g.
Each additional started 500 g adds 85 cents.

Create a `packing.Parcel(tracking, recipient, zone, grams)` with gross weight.
`dispatch.Collection` accepts parcels with add(parcel), then send(tracking) returns the printable code.
A printed code removes spaces, uses uppercase and separates groups of four with hyphens.
`labels.address(parcel)` prints that code, the uppercase name and a stamp on separate lines.
For a 501 g regional parcel the stamp is `REGIONAL 501g / 535c`.
`manifest.rows(parcels)` yields (printed code, zone, grams, cents) tuples in scan order.

Run `python3.11 -m unittest discover` from this directory. Only the standard library is needed.
