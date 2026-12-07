"""Game data model."""

from dataclasses import dataclass, field

from .player import PlayerGameStats, PlayByPlay
from .team import Team


@dataclass
class Game:
    """A scheduled game and, once played, its result."""

    week: int
    home_team: Team
    away_team: Team
    home_score: int | None = None
    away_score: int | None = None
    played: bool = False
    player_stats: list[PlayerGameStats] = field(default_factory=list)
    plays: list[PlayByPlay] = field(default_factory=list)

    def winner(self) -> Team | None:
        """Return the winning team, or ``None`` for an unplayed game or tie."""
        if not self.played or self.home_score is None or self.away_score is None:
            return None
        if self.home_score == self.away_score:
            return None
        return self.home_team if self.home_score > self.away_score else self.away_team

    def loser(self) -> Team | None:
        """Return the losing team, or ``None`` for an unplayed game or tie."""
        if not self.played or self.home_score is None or self.away_score is None:
            return None
        if self.home_score == self.away_score:
            return None
        return self.away_team if self.home_score > self.away_score else self.home_team

    def margin_of_victory(self) -> int | None:
        """Return absolute score margin for a played game."""
        if not self.played or self.home_score is None or self.away_score is None:
            return None
        return abs(self.home_score - self.away_score)
