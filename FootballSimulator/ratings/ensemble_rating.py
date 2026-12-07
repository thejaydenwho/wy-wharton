"""Weighted ensemble of normalized rating engines."""

from FootballSimulator.models.game import Game
from FootballSimulator.models.team import Team
from .base_rating import BaseRatingEngine
from .elo_rating import EloRatingEngine
from .simple_rating import SimpleRatingEngine
from .sos_rating import SOSRatingEngine


class EnsembleRatingEngine(BaseRatingEngine):
    """Combine simple, Elo, and schedule-strength indices."""

    def __init__(
        self,
        teams: list[Team],
        games: list[Game],
        simple_engine: SimpleRatingEngine | None = None,
        elo_engine: EloRatingEngine | None = None,
        sos_engine: SOSRatingEngine | None = None,
    ) -> None:
        self.simple_engine = simple_engine or SimpleRatingEngine(teams)
        self.elo_engine = elo_engine or EloRatingEngine()
        self.sos_engine = sos_engine or SOSRatingEngine(games)

    def calculate_team_rating(self, team: Team) -> float:
        """Return a 20/50/30 weighted rating on a 100-centered scale."""
        return (
            0.2 * self.simple_engine.calculate_team_rating(team)
            + 0.5 * self.elo_engine.calculate_team_rating(team)
            + 0.3 * self.sos_engine.calculate_team_rating(team)
        )
