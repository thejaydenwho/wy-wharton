"""Team data model."""

from dataclasses import dataclass, field

from FootballSimulator.models.player import Player


@dataclass
class Team:
    """A football team and its season-to-date statistics."""

    team_id: str
    team_name: str
    wins: int = 0
    losses: int = 0
    ties: int = 0
    points_for: int = 0
    points_against: int = 0
    games_played: int = 0
    offensive_rating: float = 100.0
    defensive_rating: float = 100.0
    elo_rating: float = 1500.0
    sos_rating: float = 100.0
    final_rating: float = 100.0
    home_wins: int = 0
    home_losses: int = 0
    away_wins: int = 0
    away_losses: int = 0
    roster: list[Player] = field(default_factory=list)

    @property
    def win_percentage(self) -> float:
        """Return win percentage, treating a tie as half a win."""
        if not self.games_played:
            return 0.0
        return (self.wins + self.ties * 0.5) / self.games_played
