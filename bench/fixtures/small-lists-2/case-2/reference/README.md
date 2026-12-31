# Roll Call

The choir secretary keeps one register per rehearsal. Create a list of
`roster.Singer(name, part)` entries and call `register.start(date, singers)`
with a date label such as "12 May". Names are unique within a rehearsal.
Mark arrivals with `arrive(session, name)`. A missing singer can send
apologies using `excuse(session, name)`. The last mark wins.

The seating plan uses the order soprano, alto, tenor, bass and keeps
enrolment order within each section. The sign-in list and absence report
use alphabetical order. Unmarked singers count as missing even after the
rehearsal. All records stay in memory.

## Running the tests

From this directory run `python3.11 -m unittest discover`. Only the Python 3.11 standard library is needed.
