"""Abstract interface for team rating engines."""

from abc import ABC, abstractmethod

from FootballSimulator.models.team import Team


class BaseRatingEngine(ABC):
    """Common contract for rating calculations."""

    @abstractmethod
    def calculate_team_rating(self, team: Team) -> float:
        """Calculate and return a team's rating."""
