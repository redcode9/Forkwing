"""Recent results and season records."""

from fixtures import games
from scoring import margin, outcome, points, winner


def results(season, team):
    return [
        outcome(*game.score_for(team))
        for game in games(season, team)
    ]


def form_string(season, team):
    return "".join(results(season, team))


def points_history(season, team):
    running = 0
    history = []
    for game in games(season, team):
        running += points(*game.score_for(team))
        history.append((game.round_no, running))
    return history


def biggest_win(season, team):
    wins = [
        game for game in games(season, team)
        if winner(game) == team
    ]
    return max(wins, key=margin, default=None)


def clean_sheets(season, team):
    return [
        game.round_no for game in games(season, team)
        if game.score_for(team)[1] == 0
    ]
