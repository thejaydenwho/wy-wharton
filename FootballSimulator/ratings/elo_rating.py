"""Elo rating engine."""

from collections.abc import Iterable

from FootballSimulator.models.game import Game
from FootballSimulator.models.team import Team
from .base_rating import BaseRatingEngine


class EloRatingEngine(BaseRatingEngine):
    """Maintain Elo ratings and apply game results in chronological order."""

    def __init__(self, initial_rating: float = 1500.0, k_factor: float = 20.0) -> None:
        self.initial_rating = initial_rating
        self.k_factor = k_factor
        self.ratings: dict[str, float] = {}

    def expected_result(self, team_rating: float, opponent_rating: float) -> float:
        """Return expected score from 0 to 1 for the first team."""
        return 1.0 / (1.0 + 10 ** ((opponent_rating - team_rating) / 400.0))

    def update_ratings_after_game(self, game: Game) -> None:
        """Apply one played result to the internal Elo table and team objects."""
        if not game.played or game.home_score is None or game.away_score is None:
            return
        home_id, away_id = game.home_team.team_id, game.away_team.team_id
        home = self.ratings.get(home_id, self.initial_rating)
        away = self.ratings.get(away_id, self.initial_rating)
        expected_home = self.expected_result(home, away)
        actual_home = 0.5 if game.home_score == game.away_score else (
            1.0 if game.home_score > game.away_score else 0.0
        )
        self.ratings[home_id] = home + self.k_factor * (actual_home - expected_home)
        self.ratings[away_id] = away + self.k_factor * ((1.0 - actual_home) - (1.0 - expected_home))
        game.home_team.elo_rating = self.ratings[home_id]
        game.away_team.elo_rating = self.ratings[away_id]

    def calculate_elo(self, teams: Iterable[Team], games: Iterable[Game]) -> dict[str, float]:
        """Rebuild Elo from the complete played-game history."""
        team_list = list(teams)
        self.ratings = {team.team_id: self.initial_rating for team in team_list}
        chronological_games = sorted(
            (game for game in games if game.played),
            key=lambda game: game.week,
        )
        for game in chronological_games:
            self.update_ratings_after_game(game)
        for team in team_list:
            team.elo_rating = self.ratings[team.team_id]
        return self.ratings.copy()

    def calculate_team_rating(self, team: Team) -> float:
        """Return Elo converted to an index around 100 for blending."""
        elo = self.ratings.get(team.team_id, team.elo_rating or self.initial_rating)
        return 100.0 + (elo - self.initial_rating) / 10.0
