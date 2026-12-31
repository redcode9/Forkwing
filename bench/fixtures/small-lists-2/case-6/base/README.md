# Five-a-side league

The club keeps scores from its evening football league. Each
`fixtures.Match(round_no, home, away, home_goals, away_goals)` is a
finished game. Add it with `fixtures.record(season, match)` where season
is a list. A side can play once per round.

A win earns three points, a draw one and a loss zero. Standings include
every team that has played. The order is descending points, then goal
difference, then goals scored, then team name ascending. The results page
and team card use that same scoring system. Form strings run from earliest
to latest round. Scores are entered home team first.

## Running the tests

From this directory run `python3.11 -m unittest discover`. Only the Python 3.11 standard library is needed.
