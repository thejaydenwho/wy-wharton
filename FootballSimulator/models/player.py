"""Player rosters and per-game performance records."""

from dataclasses import dataclass, field, fields


@dataclass
class PlayerStats:
    """Counting statistics accumulated by a player."""

    passing_attempts: int = 0
    completions: int = 0
    passing_yards: int = 0
    targets: int = 0
    receptions: int = 0
    receiving_yards: int = 0
    yac: int = 0
    passes_defended: int = 0
    injuries: int = 0
    touchdowns: int = 0
    interceptions: int = 0
    rushing_yards: int = 0
    tackles: int = 0
    sacks: int = 0

    def add(self, other: "PlayerStats") -> None:
        """Add another stat line to this one."""
        for stat in fields(self):
            setattr(self, stat.name, getattr(self, stat.name) + getattr(other, stat.name))


@dataclass
class Player:
    """A rostered player with role-specific skill ratings and season totals."""

    player_id: str
    name: str
    team_id: str
    position: str
    passing_rating: float
    rushing_rating: float
    receiving_rating: float
    defense_rating: float
    durability_rating: float
    season_stats: PlayerStats = field(default_factory=PlayerStats)

    @property
    def overall_rating(self) -> float:
        """Blend role-specific skills into a positional overall rating."""
        weights = {
            "QB": (0.55, 0.05, 0.10, 0.15, 0.15),
            "RB": (0.05, 0.40, 0.25, 0.10, 0.20),
            "WR": (0.05, 0.10, 0.55, 0.10, 0.20),
            "TE": (0.10, 0.15, 0.35, 0.20, 0.20),
            "OL": (0.10, 0.15, 0.05, 0.50, 0.20),
            "DL": (0.10, 0.05, 0.05, 0.60, 0.20),
            "LB": (0.10, 0.15, 0.05, 0.50, 0.20),
            "CB": (0.15, 0.05, 0.10, 0.50, 0.20),
            "S": (0.10, 0.10, 0.05, 0.55, 0.20),
        }[self.position]
        ratings = (
            self.passing_rating,
            self.rushing_rating,
            self.receiving_rating,
            self.defense_rating,
            self.durability_rating,
        )
        return round(sum(rating * weight for rating, weight in zip(ratings, weights)), 2)


@dataclass
class PlayerGameStats:
    """One player's box-score line for a game."""

    player: Player
    stats: PlayerStats = field(default_factory=PlayerStats)


@dataclass(frozen=True)
class PlayByPlay:
    """A single offensive or scoring event in a simulated game."""

    week: int
    play_number: int
    drive: int
    offense_team_id: str
    defense_team_id: str
    play_type: str
    passer_id: str = ""
    receiver_id: str = ""
    defender_id: str = ""
    yards: int = 0
    completed: bool = False
    points: int = 0
    result: str = ""
    injured_player_id: str = ""
