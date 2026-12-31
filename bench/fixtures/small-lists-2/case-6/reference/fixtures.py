"""Keep a list of completed games."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Match:
    round_no: int
    home: str
    away: str
    home_goals: int
    away_goals: int

    def __post_init__(self):
        if self.round_no < 1:
            raise ValueError("Invalid round")
        if not self.home or not self.away or self.home == self.away:
            raise ValueError("Need two different teams")
        if min(self.home_goals, self.away_goals) < 0:
            raise ValueError("Negative score")

    def teams(self):
        return self.home, self.away

    def score_for(self, team):
        if team == self.home:
            return self.home_goals, self.away_goals
        if team == self.away:
            return self.away_goals, self.home_goals
        raise KeyError(team)


def record(season, match):
    for game in season:
        if game.round_no != match.round_no:
            continue
        if set(game.teams()).intersection(match.teams()):
            raise ValueError("Team already played")
    season.append(match)


def clubs(season):
    return sorted({team for game in season for team in game.teams()})


def games(season, team):
    return sorted(
        (game for game in season if team in game.teams()),
        key=lambda game: game.round_no,
    )


def round_games(season, number):
    return sorted(
        (game for game in season if game.round_no == number),
        key=lambda game: game.home,
    )


def meetings(season, first, second):
    if first == second:
        return []
    return [game for game in games(season, first) if second in game.teams()]
