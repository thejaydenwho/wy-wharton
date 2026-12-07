"""Stochastic matchup prediction and score simulation."""

import math
import random
from dataclasses import dataclass

from FootballSimulator.models.game import Game
from FootballSimulator.models.team import Team


@dataclass(frozen=True)
class GamePrediction:
    """Expected score and home-team win probability."""

    home_expected_points: float
    away_expected_points: float
    home_win_probability: float


class GameSimulator:
    """Predict and simulate football scores from team strength indices."""

    def __init__(
        self,
        baseline_points: float = 21.5,
        score_std_dev: float = 7.0,
        seed: int | None = None,
    ) -> None:
        self.baseline_points = baseline_points
        self.score_std_dev = score_std_dev
        self.rng = random.Random(seed)

    def predict_game(
        self,
        home_team: Team,
        away_team: Team,
        home_field_adjustment: float = 2.5,
    ) -> GamePrediction:
        """Estimate scores from offense versus defense and derive win odds."""
        home_offense = max(50.0, home_team.offensive_rating)
        away_offense = max(50.0, away_team.offensive_rating)
        home_defense = max(50.0, home_team.defensive_rating)
        away_defense = max(50.0, away_team.defensive_rating)
        home_expected = self.baseline_points * (home_offense / 100) * (2 - away_defense / 100)
        away_expected = self.baseline_points * (away_offense / 100) * (2 - home_defense / 100)
        rating_edge = (home_team.final_rating - away_team.final_rating) * 0.08
        home_expected += home_field_adjustment / 2 + rating_edge
        away_expected -= home_field_adjustment / 2 + rating_edge
        home_expected = max(3.0, min(55.0, home_expected))
        away_expected = max(3.0, min(55.0, away_expected))
        score_difference = home_expected - away_expected
        standard_error = max(1.0, self.score_std_dev * math.sqrt(2))
        home_win_probability = 0.5 * (1 + math.erf(score_difference / standard_error / math.sqrt(2)))
        return GamePrediction(home_expected, away_expected, home_win_probability)

    def simulate_game(
        self,
        game: Game,
        home_field_adjustment: float = 2.5,
    ) -> Game:
        """Generate a score and mark the provided scheduled game as played."""
        prediction = self.predict_game(game.home_team, game.away_team, home_field_adjustment)
        game.home_score = max(0, min(70, round(self.rng.gauss(
            prediction.home_expected_points, self.score_std_dev
        ))))
        game.away_score = max(0, min(70, round(self.rng.gauss(
            prediction.away_expected_points, self.score_std_dev
        ))))
        if game.home_score == game.away_score:
            if self.rng.random() < 0.5:
                game.home_score += 1
            else:
                game.away_score += 1
        game.played = True
        return game
