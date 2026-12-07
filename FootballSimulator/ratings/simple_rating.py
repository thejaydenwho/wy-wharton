"""Win, offense, and defense weighted rating."""

from FootballSimulator.analytics.metrics import defensive_index, offensive_index
from FootballSimulator.analytics.metrics import (
    league_average_points_allowed,
    league_average_points_per_game,
)
from FootballSimulator.models.team import Team
from .base_rating import BaseRatingEngine


class SimpleRatingEngine(BaseRatingEngine):
    """Calculate an index centered around 100."""

    def __init__(self, teams: list[Team] | None = None) -> None:
        self.teams = teams or []

    def calculate_team_rating(self, team: Team) -> float:
        """Combine win percentage, offense, and defense indices."""
        average_points = league_average_points_per_game(self.teams)
        average_allowed = league_average_points_allowed(self.teams)
        win_index = team.win_percentage * 200 if team.games_played else 100.0
        offense = (
            offensive_index(team, average_points)
            if team.games_played
            else team.offensive_rating
        )
        defense = (
            defensive_index(team, average_allowed)
            if team.games_played
            else team.defensive_rating
        )
        return 0.4 * win_index + 0.3 * offense + 0.3 * defense
