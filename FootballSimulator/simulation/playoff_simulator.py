"""Simple single-elimination playoff simulation."""

import random

from FootballSimulator.models.game import Game
from FootballSimulator.models.team import Team
from .game_simulator import GameSimulator


class PlayoffSimulator:
    """Run a single-elimination bracket from a seeded team list."""

    def __init__(self, game_simulator: GameSimulator | None = None, seed: int | None = None) -> None:
        self.game_simulator = game_simulator or GameSimulator(seed=seed)
        self.rng = random.Random(seed)

    def simulate(self, seeds: list[Team], week: int = 1) -> tuple[Team, list[Game]]:
        """Return champion and all playoff games; a bye advances odd-team rounds."""
        if len(seeds) < 2:
            raise ValueError("At least two teams are required for a playoff.")
        remaining = list(seeds)
        games: list[Game] = []
        while len(remaining) > 1:
            self.rng.shuffle(remaining)
            next_round: list[Team] = []
            if len(remaining) % 2:
                next_round.append(remaining.pop())
            for index in range(0, len(remaining), 2):
                game = Game(week, remaining[index], remaining[index + 1])
                self.game_simulator.simulate_game(game)
                games.append(game)
                winner = game.winner()
                if winner is None:
                    raise RuntimeError("A completed playoff game must have a winner.")
                next_round.append(winner)
            remaining = next_round
            week += 1
        return remaining[0], games
