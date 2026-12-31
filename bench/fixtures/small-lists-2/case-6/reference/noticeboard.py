"""Text to pin up after the evening games."""

from fixtures import round_games
from form import form_string
from scoring import points, scoreline
from table import standings, team_row


def results_page(season, number):
    lines = [f"Round {number}"]
    for game in round_games(season, number):
        lines.append(scoreline(game))
    return "\n".join(lines)


def team_card(season, team):
    season = list(season)
    row = team_row(season, team)
    return "\n".join([
        row.team,
        f"Played: {row.played}",
        f"Points: {row.points}",
        f"Form: {form_string(season, team)}",
    ])


def ladder(season):
    return [
        f"{rank}. {row.team} {row.points} pts ({row.difference:+d})"
        for rank, row in enumerate(standings(season), 1)
    ]


def match_slip(game):
    home = points(game.home_goals, game.away_goals)
    away = points(game.away_goals, game.home_goals)
    return "\n".join([
        scoreline(game),
        f"{game.home} +{home}",
        f"{game.away} +{away}",
    ])


def goal_total(season, number):
    return sum(
        game.home_goals + game.away_goals
        for game in round_games(season, number)
    )
