# Corner shop parcel point

Scan a delivery into a daily manifest and assign a locker or the staffed
counter. Parcel records carry a tracking code, an optional locker number
and a date of arrival. Locker numbers start at one.

Use manifest.receive for intake and manifest.collect for handover.
Closing reports list parcels by location and flag expired pickups.

Run the test suite from this directory with `python3.11 -m unittest`.
