"""Build a fresh table whenever the scorebook changes."""

from dataclasses import dataclass

from fixtures import clubs, games
from scoring import points


@dataclass
class Row:
    team: str
    played: int = 0
    scored: int = 0
    conceded: int = 0
    points: int = 0

    @property
    def difference(self):
        return self.scored - self.conceded


def team_row(season, team):
    row = Row(team)
    for game in games(season, team):
        scored, conceded = game.score_for(team)
        row.played += 1
        row.scored += scored
        row.conceded += conceded
        row.points += points(scored, conceded)
    return row


def rank_key(row):
    return -row.points, -row.difference, -row.scored, row.team


def standings(season):
    season = list(season)
    rows = [team_row(season, team) for team in clubs(season)]
    return sorted(rows, key=rank_key)


def position(season, team):
    for index, row in enumerate(standings(season), 1):
        if row.team == team:
            return index
    return None


def as_of(season, number):
    return standings(game for game in season if game.round_no <= number)


def top_attack(season):
    rows = standings(season)
    peak = max((row.scored for row in rows), default=0)
    return sorted(row.team for row in rows if row.scored == peak)
