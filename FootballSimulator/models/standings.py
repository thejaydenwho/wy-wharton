"""Standings representation."""

from dataclasses import dataclass

from .team import Team


@dataclass(frozen=True)
class StandingsEntry:
    """A team's position in the standings."""

    rank: int
    team: Team


@dataclass(frozen=True)
class Standings:
    """Ordered standings table."""

    entries: tuple[StandingsEntry, ...]

    @classmethod
    def from_teams(cls, teams: list[Team]) -> "Standings":
        """Sort teams by win percentage, wins, point differential, then name."""
        ordered = sorted(
            teams,
            key=lambda team: (
                team.win_percentage,
                team.wins,
                team.points_for - team.points_against,
                team.team_name.casefold(),
            ),
            reverse=True,
        )
        return cls(tuple(StandingsEntry(index, team) for index, team in enumerate(ordered, 1)))
