# Reading room circulation

The volunteer desk indexes donations by copy barcode. Use
`catalog.index(copies)` to build a catalog and `desk.checkout` to update it.
A shelf identifies the physical location of a copy. Reservations are queues
of reader IDs kept separately from copy records.

The desk stores dates without a time of day. A loan is overdue on the day
after its due date. CSV imports expect a header row and unique barcodes.

Run the test suite from this directory with `python3.11 -m unittest`.
