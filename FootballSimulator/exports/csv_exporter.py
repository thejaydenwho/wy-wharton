"""CSV exports for standings, ratings, and game history."""

import csv
from pathlib import Path
from collections.abc import Iterable

from FootballSimulator.models.game import Game
from FootballSimulator.models.standings import Standings
from FootballSimulator.models.team import Team


class CSVExporter:
    """Write application results in portable CSV formats."""

    @staticmethod
    def clear_results(directory: str | Path) -> None:
        """Clear prior season result files before starting a new simulation."""
        destination = Path(directory)
        destination.mkdir(parents=True, exist_ok=True)
        for name in ("games.csv", "ratings.csv", "standings.csv"):
            (destination / name).write_text("", encoding="utf-8")

    @staticmethod
    def _write(path: str | Path, headers: list[str], rows: Iterable[dict[str, object]]) -> None:
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=headers)
            writer.writeheader()
            writer.writerows(rows)

    def export_standings(self, standings: Standings, path: str | Path) -> None:
        """Export ordered team records."""
        fields = [
            "rank", "team_id", "team_name", "wins", "losses", "ties",
            "win_percentage", "points_for", "points_against", "games_played",
        ]
        rows = [
            {
                "rank": entry.rank,
                "team_id": entry.team.team_id,
                "team_name": entry.team.team_name,
                "wins": entry.team.wins,
                "losses": entry.team.losses,
                "ties": entry.team.ties,
                "win_percentage": f"{entry.team.win_percentage:.3f}",
                "points_for": entry.team.points_for,
                "points_against": entry.team.points_against,
                "games_played": entry.team.games_played,
            }
            for entry in standings.entries
        ]
        self._write(path, fields, rows)

    def export_ratings(self, teams: Iterable[Team], path: str | Path) -> None:
        """Export each team's component and overall ratings."""
        fields = [
            "team_id", "team_name", "offensive_rating", "defensive_rating",
            "elo_rating", "sos_rating", "final_rating",
        ]
        rows = [
            {
                "team_id": team.team_id,
                "team_name": team.team_name,
                "offensive_rating": f"{team.offensive_rating:.2f}",
                "defensive_rating": f"{team.defensive_rating:.2f}",
                "elo_rating": f"{team.elo_rating:.2f}",
                "sos_rating": f"{team.sos_rating:.2f}",
                "final_rating": f"{team.final_rating:.2f}",
            }
            for team in teams
        ]
        self._write(path, fields, rows)

    def export_season_results(self, games: Iterable[Game], path: str | Path) -> None:
        """Export completed games."""
        self.export_game_logs(games, path)

    def export_game_logs(self, games: Iterable[Game], path: str | Path) -> None:
        """Export scheduled and played game details."""
        fields = [
            "week", "home_team", "away_team", "home_score", "away_score", "played",
        ]
        rows = [
            {
                "week": game.week,
                "home_team": game.home_team.team_id,
                "away_team": game.away_team.team_id,
                "home_score": "" if game.home_score is None else game.home_score,
                "away_score": "" if game.away_score is None else game.away_score,
                "played": game.played,
            }
            for game in games
        ]
        self._write(path, fields, rows)
