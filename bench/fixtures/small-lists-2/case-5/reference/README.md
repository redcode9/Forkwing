# Garden gauge

A volunteer weather station logs one afternoon observation per day.
Use `observations.Reading(day, celsius, rain, wind)` with an ISO day,
degrees Celsius, daily rain in millimetres and peak wind in km/h.
`observations.record(log, reading)` appends to a list and rejects duplicate
dates. Missing days stay missing.

The noticeboard and the daily email both use Celsius with one decimal
place and a °C suffix. The wet-day count includes any positive rain.
A frost means a temperature strictly below zero. A wind warning starts at
60 km/h. The archive uses CSV and retains the original measurements.

## Running the tests

From this directory run `python3.11 -m unittest discover`. Only the Python 3.11 standard library is needed.
