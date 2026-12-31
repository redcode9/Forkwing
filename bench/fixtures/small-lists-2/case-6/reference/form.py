"""Recent results and season records."""

from fixtures import games
from scoring import margin, outcome, points, winner


def results(season, team):
    return [
        outcome(*game.score_for(team))
        for game in games(season, team)
    ]


def form_string(season, team, last=None):
    if last is not None and last < 0:
        raise ValueError("Negative limit")
    text = "".join(results(season, team))
    if last is None:
        return text
    return text[-last:] if last else ""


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


def unbeaten(season, team):
    count = 0
    for result in reversed(results(season, team)):
        if result == "L":
            break
        count += 1
    return count
