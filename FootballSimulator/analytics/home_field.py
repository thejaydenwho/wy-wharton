"""League-level home-field advantage calculations."""

from collections.abc import Iterable

from FootballSimulator.models.game import Game


def calculate_home_field_advantage(games: Iterable[Game], default_bonus: float = 2.5) -> float:
    """Estimate home scoring advantage in points from played games."""
    played = [
        game
        for game in games
        if game.played and game.home_score is not None and game.away_score is not None
    ]
    if not played:
        return default_bonus
    return sum(game.home_score - game.away_score for game in played) / len(played)


def home_win_percentage(games: Iterable[Game]) -> float:
    """Return home win percentage, with ties counting as half a win."""
    played = [
        game
        for game in games
        if game.played and game.home_score is not None and game.away_score is not None
    ]
    if not played:
        return 0.0
    return sum(
        1.0 if game.home_score > game.away_score else
        0.5 if game.home_score == game.away_score else 0.0
        for game in played
    ) / len(played)


def average_home_scoring_difference(games: Iterable[Game]) -> float:
    """Return average points scored above the opponent by home teams."""
    played = [
        game
        for game in games
        if game.played and game.home_score is not None and game.away_score is not None
    ]
    if not played:
        return 0.0
    return sum(game.home_score - game.away_score for game in played) / len(played)
