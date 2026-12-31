"""Results from a single team's point of view."""


def outcome(scored, conceded):
    if scored > conceded:
        return "W"
    if scored < conceded:
        return "L"
    return "D"


def points(scored, conceded, win=3):
    if scored > conceded:
        return win
    if scored == conceded:
        return 1
    return 0


def winner(match):
    if match.home_goals > match.away_goals:
        return match.home
    if match.home_goals < match.away_goals:
        return match.away
    return None


def margin(match):
    return abs(match.home_goals - match.away_goals)


def scoreline(match):
    return (
        f"{match.home} {match.home_goals}-"
        f"{match.away_goals} {match.away}"
    )


def opponent(match, team):
    if team == match.home:
        return match.away
    if team == match.away:
        return match.home
    raise KeyError(team)
