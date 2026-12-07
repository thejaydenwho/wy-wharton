"""Generate balanced fictional player rosters."""

import random

from FootballSimulator.models.player import Player, PlayerStats
from FootballSimulator.models.team import Team

ROSTER_POSITIONS = (
    ("QB", 2),
    ("RB", 3),
    ("WR", 8),
    ("TE", 3),
    ("OL", 5),
    ("DL", 4),
    ("LB", 3),
    ("CB", 2),
    ("S", 2),
)


def generate_roster(team: Team, rng: random.Random) -> list[Player]:
    """Create a 32-player roster with skill levels centered on team strength."""
    team_adjustment = (team.final_rating - 100.0) * 0.25
    players: list[Player] = []
    for position, count in ROSTER_POSITIONS:
        for depth in range(1, count + 1):
            ratings = [
                round(max(35.0, min(99.0, rng.gauss(72.0 + team_adjustment, 10.0))), 1)
                for _ in range(5)
            ]
            player_id = f"{team.team_id}-{position}{depth:02d}"
            players.append(
                Player(
                    player_id=player_id,
                    name=f"{team.team_name} {position} {depth}",
                    team_id=team.team_id,
                    position=position,
                    passing_rating=ratings[0],
                    rushing_rating=ratings[1],
                    receiving_rating=ratings[2],
                    defense_rating=ratings[3],
                    durability_rating=ratings[4],
                    season_stats=PlayerStats(),
                )
            )
    return players
