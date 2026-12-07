"""Focused tests for core season, rating, and import/export behavior."""

import csv
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from tkinter import TclError

from FootballSimulator import main as app_main
from FootballSimulator.analytics.home_field import calculate_home_field_advantage
from FootballSimulator.importers.csv_importer import CSVImporter
from FootballSimulator.importers.random_generator import generate_random_schedule, generate_teams
from FootballSimulator.models.game import Game
from FootballSimulator.models.season import Season
from FootballSimulator.models.team import Team
from FootballSimulator.ratings.elo_rating import EloRatingEngine
from FootballSimulator.ratings.simple_rating import SimpleRatingEngine
from FootballSimulator.simulation.game_simulator import GameSimulator


class FootballSimulatorTests(unittest.TestCase):
    def test_round_robin_schedule_has_each_pair_once(self) -> None:
        teams = generate_teams(6, seed=7)
        schedule = generate_random_schedule(teams, seed=7)
        pairs = {
            frozenset((game.home_team.team_id, game.away_team.team_id))
            for game in schedule
        }
        self.assertEqual(len(schedule), 15)
        self.assertEqual(len(pairs), 15)

    def test_season_updates_records_and_elo_once(self) -> None:
        teams = [Team("A", "A"), Team("B", "B")]
        game = Game(1, teams[0], teams[1])
        season = Season(teams, [game], GameSimulator(seed=2))
        season.play_week()
        self.assertEqual(sum(team.games_played for team in teams), 2)
        self.assertEqual(teams[0].elo_rating + teams[1].elo_rating, 3000)
        self.assertEqual(season.current_week, 1)

    def test_elo_rewards_upset_more_than_expected_win(self) -> None:
        engine = EloRatingEngine()
        favorite = Team("F", "Favorite")
        underdog = Team("U", "Underdog")
        engine.ratings = {"F": 1700, "U": 1300}
        before = engine.ratings["U"]
        engine.update_ratings_after_game(Game(1, underdog, favorite, 20, 10, True))
        upset_gain = engine.ratings["U"] - before
        engine.ratings = {"F": 1300, "U": 1700}
        before = engine.ratings["U"]
        engine.update_ratings_after_game(Game(1, underdog, favorite, 20, 10, True))
        expected_win_gain = engine.ratings["U"] - before
        self.assertGreater(upset_gain, expected_win_gain)

    def test_initial_simple_ratings_are_centered_at_100(self) -> None:
        teams = [Team("A", "A")]
        engine = SimpleRatingEngine(teams)
        self.assertEqual(engine.calculate_team_rating(teams[0]), 100)

    def test_schedule_and_results_csv_round_trip(self) -> None:
        teams = [Team("A", "Alpha"), Team("B", "Beta")]
        with tempfile.TemporaryDirectory() as directory:
            schedule_path = Path(directory) / "schedule.csv"
            with schedule_path.open("w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(("week", "home_team", "away_team"))
                writer.writerow((1, "A", "B"))
            games = CSVImporter().load_schedule(schedule_path, teams)
        self.assertEqual(len(games), 1)
        self.assertIs(games[0].home_team, teams[0])

    def test_home_field_adjustment_uses_completed_games(self) -> None:
        home, away = Team("H", "Home"), Team("A", "Away")
        games = [Game(1, home, away, 24, 20, True), Game(2, home, away)]
        self.assertEqual(calculate_home_field_advantage(games), 4.0)

    def test_headless_gui_error_explains_cli_alternative(self) -> None:
        stderr = io.StringIO()
        with (
            patch.object(sys, "argv", ["football-simulator", "--teams", "2"]),
            patch(
                "FootballSimulator.gui.app.launch_app",
                side_effect=TclError("no display name and no $DISPLAY environment variable"),
            ),
            contextlib.redirect_stderr(stderr),
            self.assertRaises(SystemExit) as error,
        ):
            app_main.main()
        self.assertEqual(error.exception.code, 2)
        self.assertIn("no graphical display is available", stderr.getvalue())
        self.assertIn("--simulate", stderr.getvalue())

    def test_cli_simulation_clears_previous_exports_before_playing(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output_paths = [
                Path(directory) / f"{name}.csv"
                for name in ("games", "ratings", "standings")
            ]
            for path in output_paths:
                path.write_text("stale data\n", encoding="utf-8")

            simulate_game = GameSimulator.simulate_game

            def check_files_are_cleared(
                simulator: GameSimulator,
                game: Game,
                home_field_adjustment: float = 2.5,
            ) -> Game:
                self.assertTrue(all(path.read_text(encoding="utf-8") == "" for path in output_paths))
                return simulate_game(simulator, game, home_field_adjustment)

            with (
                patch.object(
                    sys,
                    "argv",
                    ["football-simulator", "--simulate", "--teams", "2", "--output", directory],
                ),
                patch.object(GameSimulator, "simulate_game", check_files_are_cleared),
            ):
                app_main.main()

            self.assertTrue(all(path.read_text(encoding="utf-8").strip() for path in output_paths))

    def test_player_mode_generates_rosters_plays_stats_and_csv_exports(self) -> None:
        teams = generate_teams(2, seed=7)
        game = Game(1, teams[0], teams[1])
        season = Season(
            teams,
            [game],
            GameSimulator(seed=2),
            players_enabled=True,
            player_seed=5,
        )
        self.assertEqual([len(team.roster) for team in teams], [32, 32])

        season.play_game(game)

        self.assertEqual(len(game.player_stats), 64)
        self.assertGreater(len(game.plays), 0)
        self.assertEqual(
            sum(
                play.points
                for play in game.plays
                if play.offense_team_id == teams[0].team_id
            ),
            game.home_score,
        )
        self.assertEqual(
            sum(
                play.points
                for play in game.plays
                if play.offense_team_id == teams[1].team_id
            ),
            game.away_score,
        )
        self.assertTrue(any(line.stats.passing_attempts for line in game.player_stats))
        self.assertTrue(any(line.stats.rushing_yards for line in game.player_stats))
        for line in game.player_stats:
            self.assertEqual(line.player.season_stats, line.stats)

        with tempfile.TemporaryDirectory() as directory:
            paths = season.export_results(directory)
            self.assertTrue(
                {"players", "player_stats", "plays"}.issubset(paths)
            )
            with paths["players"].open(encoding="utf-8") as file:
                self.assertEqual(len(list(csv.DictReader(file))), 64)
            with paths["player_stats"].open(encoding="utf-8") as file:
                self.assertEqual(len(list(csv.DictReader(file))), 64)
            with paths["plays"].open(encoding="utf-8") as file:
                self.assertEqual(len(list(csv.DictReader(file))), len(game.plays))

    def test_player_mode_is_disabled_by_default(self) -> None:
        teams = generate_teams(2, seed=7)
        game = Game(1, teams[0], teams[1])
        season = Season(teams, [game], GameSimulator(seed=2))

        season.play_week()

        self.assertTrue(all(not team.roster for team in teams))
        self.assertFalse(game.player_stats)
        self.assertFalse(game.plays)

    def test_players_cli_switch_exports_player_files(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            with (
                patch.object(
                    sys,
                    "argv",
                    [
                        "football-simulator",
                        "--simulate",
                        "--teams",
                        "2",
                        "--seed",
                        "7",
                        "--output",
                        directory,
                        "--players",
                    ],
                ),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                app_main.main()

            for name in ("players.csv", "player_game_stats.csv", "plays.csv"):
                self.assertTrue((Path(directory) / name).is_file())
            with (Path(directory) / "players.csv").open(encoding="utf-8") as file:
                self.assertEqual(len(list(csv.DictReader(file))), 64)


if __name__ == "__main__":
    unittest.main()
