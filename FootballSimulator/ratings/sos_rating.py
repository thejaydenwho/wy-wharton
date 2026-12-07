"""Strength-of-schedule rating engine."""

from FootballSimulator.analytics.strength_of_schedule import (
    average_opponent_elo,
    average_opponent_rating,
    average_opponent_win_percentage,
)
from FootballSimulator.models.game import Game
from FootballSimulator.models.team import Team
from .base_rating import BaseRatingEngine


class SOSRatingEngine(BaseRatingEngine):
    """Rate schedule difficulty from opponent rating, Elo, and record."""

    def __init__(self, games: list[Game] | None = None) -> None:
        self.games = games or []

    def calculate_team_rating(self, team: Team) -> float:
        """Return SOS on a normalized index centered around 100."""
        rating = average_opponent_rating(team, self.games)
        elo_index = 100.0 + (average_opponent_elo(team, self.games) - 1500.0) / 10.0
        record_index = average_opponent_win_percentage(team, self.games)
        return 0.4 * rating + 0.3 * elo_index + 0.3 * record_index
