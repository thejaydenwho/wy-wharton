"""CSV exports for standings, ratings, and game history."""

import csv
from collections.abc import Iterable
from dataclasses import fields
from pathlib import Path

from FootballSimulator.models.game import Game
from FootballSimulator.models.player import PlayerStats
from FootballSimulator.models.standings import Standings
from FootballSimulator.models.team import Team


class CSVExporter:
    """Write application results in portable CSV formats."""

    @staticmethod
    def clear_results(directory: str | Path) -> None:
        """Clear prior season result files before starting a new simulation."""
        destination = Path(directory)
        destination.mkdir(parents=True, exist_ok=True)
        for name in (
            "games.csv",
            "ratings.csv",
            "standings.csv",
            "players.csv",
            "player_game_stats.csv",
            "plays.csv",
        ):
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

    def export_player_results(
        self,
        teams: Iterable[Team],
        games: Iterable[Game],
        directory: str | Path,
    ) -> dict[str, Path]:
        """Export rosters, per-game player stats, and play-by-play."""
        destination = Path(directory)
        players = [player for team in teams for player in team.roster]
        game_list = list(games)
        stat_fields = [stat.name for stat in fields(PlayerStats)]
        paths = {
            "players": destination / "players.csv",
            "player_stats": destination / "player_game_stats.csv",
            "plays": destination / "plays.csv",
        }
        player_fields = [
            "player_id", "name", "team_id", "position", "overall_rating",
            "passing_rating", "rushing_rating", "receiving_rating",
            "defense_rating", "durability_rating", *stat_fields,
        ]
        self._write(
            paths["players"],
            player_fields,
            (
                {
                    "player_id": player.player_id,
                    "name": player.name,
                    "team_id": player.team_id,
                    "position": player.position,
                    "overall_rating": player.overall_rating,
                    "passing_rating": player.passing_rating,
                    "rushing_rating": player.rushing_rating,
                    "receiving_rating": player.receiving_rating,
                    "defense_rating": player.defense_rating,
                    "durability_rating": player.durability_rating,
                    **{
                        stat: getattr(player.season_stats, stat)
                        for stat in stat_fields
                    },
                }
                for player in players
            ),
        )
        self._write(
            paths["player_stats"],
            [
                "week",
                "home_team",
                "away_team",
                "player_id",
                "name",
                "team_id",
                "position",
                *stat_fields,
            ],
            (
                {
                    "week": game.week,
                    "home_team": game.home_team.team_id,
                    "away_team": game.away_team.team_id,
                    "player_id": line.player.player_id,
                    "name": line.player.name,
                    "team_id": line.player.team_id,
                    "position": line.player.position,
                    **{
                        stat: getattr(line.stats, stat)
                        for stat in stat_fields
                    },
                }
                for game in game_list
                for line in game.player_stats
            ),
        )
        self._write(
            paths["plays"],
            [
                "week", "play_number", "drive", "offense_team_id", "defense_team_id",
                "play_type", "passer_id", "receiver_id", "defender_id", "yards",
                "completed", "points", "result", "injured_player_id",
            ],
            (
                {
                    name: getattr(play, name)
                    for name in (
                        "week", "play_number", "drive", "offense_team_id",
                        "defense_team_id", "play_type", "passer_id", "receiver_id",
                        "defender_id", "yards", "completed", "points", "result",
                        "injured_player_id",
                    )
                }
                for game in game_list
                for play in game.plays
            ),
        )
        return paths
