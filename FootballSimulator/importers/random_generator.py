"""Random team and round-robin schedule generation."""

import random

from FootballSimulator.models.game import Game
from FootballSimulator.models.team import Team


def generate_teams(
    count: int = 32,
    seed: int | None = None,
    team_names: list[str] | None = None,
) -> list[Team]:
    """Generate fictional teams with reproducible, varied baseline indices."""
    if count < 2:
        raise ValueError("At least two teams are required.")
    rng = random.Random(seed)
    teams: list[Team] = []
    for index in range(count):
        team_id = f"T{index + 1}"
        name = team_names[index] if team_names and index < len(team_names) else team_id
        offense = round(rng.uniform(85, 115), 1)
        defense = round(rng.uniform(85, 115), 1)
        base_rating = round((offense + defense) / 2, 1)
        teams.append(
            Team(
                team_id=team_id,
                team_name=name,
                offensive_rating=offense,
                defensive_rating=defense,
                final_rating=base_rating,
            )
        )
    return teams


def generate_random_schedule(
    teams: list[Team],
    seed: int | None = None,
) -> list[Game]:
    """Generate a shuffled full round-robin schedule (one game per pair)."""
    if len(teams) < 2:
        raise ValueError("At least two teams are required to generate a schedule.")
    rng = random.Random(seed)
    rotation: list[Team | None] = list(teams)
    rng.shuffle(rotation)
    if len(rotation) % 2 == 1:
        rotation.append(None)
    schedule: list[Game] = []
    rounds = len(rotation) - 1
    for week in range(1, rounds + 1):
        half = len(rotation) // 2
        for index in range(half):
            first, second = rotation[index], rotation[-(index + 1)]
            if first is None or second is None:
                continue
            if rng.random() < 0.5:
                first, second = second, first
            schedule.append(Game(week, first, second))
        rotation = [rotation[0], rotation[-1], *rotation[1:-1]]
    return schedule
