The lookup now signals a missing copy with an exception. The pull list still checks for a None result. A stale barcode raises KeyError before the list can skip it and process the remaining requests.
