# Second Chance

The shelter tracks animals from intake to adoption. Start with an empty
array and call `intake.admit(pets, id, name, species, age)`. The return
value is the live record. Age is in whole months at intake. IDs are unique
and stay in use after adoption. Each animal starts as available.

Use `placement.hold(pet, person)` for a pending adoption and
`placement.release(pet)` if it falls through. A held animal can only go
home with the named person. Adoption is final. The website and printable
directory only list available animals, in intake order. Their labels read
"Name (species)". The internal census includes every status.

No personal information is written to disk. Pass the original records to
the placement and care functions so the desk and kennels see the same data.

## Running the tests

From this directory run `node --test` with Node 20. No packages are needed.
