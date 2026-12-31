# Contact desk

Plan a photographer's proof sheets and web exports using metadata only.
Create records with `photo(path, width, height, rating = 0)` from catalog.mjs.
JPEG and PNG names are accepted. Stars run from 0 to 5.

`legend(items)` in proofs.mjs prints one line per image, e.g. `001-red-fox.jpg | Red Fox`.
Numbers restart at 1 on each page. File slugs use lowercase ASCII words separated by hyphens.
`manifest(items, limit)` in delivery.mjs returns {source, file, width, height} rows in input order.
Images keep their aspect ratio within a square limit, rounded to the nearest pixel with a minimum of one.
Small images keep their original size. The same rule centers thumbnails in square tiles.

Run `node --test` from this directory with Node 20. No packages are needed.
