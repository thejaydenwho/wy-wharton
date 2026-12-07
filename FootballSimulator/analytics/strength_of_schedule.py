"""Opponent-based strength-of-schedule calculations."""

from collections.abc import Iterable

from FootballSimulator.models.game import Game
from FootballSimulator.models.team import Team


def opponents_for(team: Team, games: Iterable[Game]) -> list[Team]:
    """Return opponents from played games involving a team."""
    opponents: list[Team] = []
    for game in games:
        if not game.played:
            continue
        if game.home_team.team_id == team.team_id:
            opponents.append(game.away_team)
        elif game.away_team.team_id == team.team_id:
            opponents.append(game.home_team)
    return opponents


def average_opponent_rating(team: Team, games: Iterable[Game]) -> float:
    """Return mean opponent final rating, defaulting to league-average 100."""
    opponents = opponents_for(team, games)
    return sum(opponent.final_rating for opponent in opponents) / len(opponents) if opponents else 100.0


def average_opponent_elo(team: Team, games: Iterable[Game]) -> float:
    """Return mean opponent Elo, defaulting to the initial 1500."""
    opponents = opponents_for(team, games)
    return sum(opponent.elo_rating for opponent in opponents) / len(opponents) if opponents else 1500.0


def average_opponent_win_percentage(team: Team, games: Iterable[Game]) -> float:
    """Return mean opponent win percentage on a 0-100 scale."""
    opponents = opponents_for(team, games)
    return (
        sum(opponent.win_percentage for opponent in opponents) / len(opponents) * 100
        if opponents
        else 50.0
    )
