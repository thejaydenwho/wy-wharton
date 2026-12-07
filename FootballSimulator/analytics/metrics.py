"""League-normalized offensive and defensive metrics."""

from collections.abc import Iterable

from FootballSimulator.models.team import Team


def _league_average(teams: Iterable[Team], stat: str) -> float:
    teams = list(teams)
    total_games = sum(team.games_played for team in teams)
    if not total_games:
        return 0.0
    return sum(getattr(team, stat) for team in teams) / total_games


def league_average_points_per_game(teams: Iterable[Team]) -> float:
    """Return league points scored per team-game."""
    return _league_average(teams, "points_for")


def league_average_points_allowed(teams: Iterable[Team]) -> float:
    """Return league points allowed per team-game."""
    return _league_average(teams, "points_against")


def offensive_index(team: Team, league_average: float) -> float:
    """Return scoring index where league average is 100."""
    if not team.games_played or league_average <= 0:
        return 100.0
    return (team.points_for / team.games_played) / league_average * 100


def defensive_index(team: Team, league_average_allowed: float) -> float:
    """Return defensive index where higher values mean fewer points allowed."""
    if not team.games_played or league_average_allowed <= 0:
        return 100.0
    points_allowed = team.points_against / team.games_played
    if points_allowed <= 0:
        return 150.0
    return league_average_allowed / points_allowed * 100


def update_team_metrics(teams: list[Team]) -> None:
    """Refresh each team's offense and defense indices using league averages."""
    average_points = league_average_points_per_game(teams)
    average_allowed = league_average_points_allowed(teams)
    for team in teams:
        team.offensive_rating = offensive_index(team, average_points)
        team.defensive_rating = defensive_index(team, average_allowed)
