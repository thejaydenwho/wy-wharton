"""CSV loading for teams, schedules, and game results."""

import csv
from pathlib import Path

from FootballSimulator.models.game import Game
from FootballSimulator.models.team import Team


class CSVImporter:
    """Load domain objects from the project's documented CSV formats."""

    @staticmethod
    def _read_rows(path: str | Path) -> list[dict[str, str]]:
        with Path(path).open("r", newline="", encoding="utf-8-sig") as file:
            return list(csv.DictReader(file))

    @staticmethod
    def _team_lookup(teams: list[Team]) -> dict[str, Team]:
        lookup = {team.team_id: team for team in teams}
        if len(lookup) != len(teams):
            raise ValueError("Team IDs must be unique.")
        return lookup

    def load_teams(self, path: str | Path) -> list[Team]:
        """Load team records, accepting the team's optional stat columns."""
        teams: list[Team] = []
        for row in self._read_rows(path):
            if not row.get("team_id") or not row.get("team_name"):
                raise ValueError("Each team row must include team_id and team_name.")
            def integer(field: str) -> int:
                return int(row.get(field, "").strip() or 0)

            def rating(field: str, default: float) -> float:
                return float(row.get(field, "").strip() or default)

            teams.append(
                Team(
                    team_id=row["team_id"].strip(),
                    team_name=row["team_name"].strip(),
                    wins=integer("wins"),
                    losses=integer("losses"),
                    ties=integer("ties"),
                    points_for=integer("points_for"),
                    points_against=integer("points_against"),
                    games_played=integer("games_played"),
                    offensive_rating=rating("offensive_rating", 100),
                    defensive_rating=rating("defensive_rating", 100),
                    elo_rating=rating("elo_rating", 1500),
                    sos_rating=rating("sos_rating", 100),
                    final_rating=rating("final_rating", 100),
                    home_wins=integer("home_wins"),
                    home_losses=integer("home_losses"),
                    away_wins=integer("away_wins"),
                    away_losses=integer("away_losses"),
                )
            )
        if len({team.team_id for team in teams}) != len(teams):
            raise ValueError("Team IDs must be unique.")
        return teams

    def load_schedule(self, path: str | Path, teams: list[Team]) -> list[Game]:
        """Load unplayed schedule rows using team IDs."""
        lookup = self._team_lookup(teams)
        games: list[Game] = []
        for row in self._read_rows(path):
            try:
                games.append(
                    Game(
                        week=int(row["week"]),
                        home_team=lookup[row["home_team"]],
                        away_team=lookup[row["away_team"]],
                    )
                )
            except (KeyError, ValueError) as error:
                raise ValueError(f"Invalid schedule row: {row}") from error
        return games

    def load_games(self, path: str | Path, teams: list[Team]) -> list[Game]:
        """Load game logs, including optional played results."""
        lookup = self._team_lookup(teams)
        games: list[Game] = []
        for row in self._read_rows(path):
            try:
                played = row.get("played", "").strip().lower() in {"1", "true", "yes"}
                home_score = int(row["home_score"]) if row.get("home_score", "").strip() else None
                away_score = int(row["away_score"]) if row.get("away_score", "").strip() else None
                if played and (home_score is None or away_score is None):
                    raise ValueError("Played games must include both scores.")
                games.append(
                    Game(
                        week=int(row["week"]),
                        home_team=lookup[row["home_team"]],
                        away_team=lookup[row["away_team"]],
                        home_score=home_score,
                        away_score=away_score,
                        played=played,
                    )
                )
            except (KeyError, ValueError) as error:
                raise ValueError(f"Invalid game row: {row}") from error
        return games
