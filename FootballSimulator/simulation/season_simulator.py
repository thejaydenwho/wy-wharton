"""Season-level simulation facade."""

from FootballSimulator.models.game import Game
from FootballSimulator.models.season import Season


class SeasonSimulator:
    """Expose game, week, and season simulation through one service."""

    def __init__(self, season: Season) -> None:
        self.season = season

    def simulate_game(self, game: Game) -> Game:
        """Simulate one game and update its season records and ratings."""
        return self.season.play_game(game)

    def simulate_week(self) -> list[Game]:
        """Simulate the next unplayed week."""
        return self.season.play_week()

    def simulate_season(self) -> list[Game]:
        """Simulate all remaining scheduled games."""
        return self.season.play_full_season()
