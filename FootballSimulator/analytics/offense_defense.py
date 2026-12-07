"""Convenience calculations for team offensive and defensive strength."""

from FootballSimulator.analytics.metrics import (
    defensive_index,
    league_average_points_allowed,
    league_average_points_per_game,
    offensive_index,
)
from FootballSimulator.models.team import Team


def calculate_offensive_strength(teams: list[Team]) -> dict[str, float]:
    """Return each team's points-per-game index (100 is league average)."""
    average = league_average_points_per_game(teams)
    return {team.team_id: offensive_index(team, average) for team in teams}


def calculate_defensive_strength(teams: list[Team]) -> dict[str, float]:
    """Return each team's points-allowed index (higher is better)."""
    average = league_average_points_allowed(teams)
    return {team.team_id: defensive_index(team, average) for team in teams}
