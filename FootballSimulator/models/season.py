"""Season coordinator and stateful season operations."""

import random
from pathlib import Path

from FootballSimulator.analytics.home_field import calculate_home_field_advantage
from FootballSimulator.analytics.metrics import update_team_metrics
from FootballSimulator.importers.player_generator import generate_roster
from FootballSimulator.models.game import Game
from FootballSimulator.models.player import PlayerStats
from FootballSimulator.models.standings import Standings
from FootballSimulator.models.team import Team
from FootballSimulator.ratings.elo_rating import EloRatingEngine
from FootballSimulator.ratings.ensemble_rating import EnsembleRatingEngine
from FootballSimulator.ratings.simple_rating import SimpleRatingEngine
from FootballSimulator.ratings.sos_rating import SOSRatingEngine
from FootballSimulator.simulation.game_simulator import GameSimulator
from FootballSimulator.simulation.player_game_simulator import PlayerGameSimulator


class Season:
    """Own teams, schedule, results, ratings, and weekly simulation state."""

    def __init__(
        self,
        teams: list[Team] | None = None,
        schedule: list[Game] | None = None,
        game_simulator: GameSimulator | None = None,
        elo_engine: EloRatingEngine | None = None,
        default_home_field_advantage: float = 2.5,
        players_enabled: bool = False,
        player_seed: int | None = None,
    ) -> None:
        self.teams = teams or []
        self.schedule = schedule or []
        self.games: list[Game] = [game for game in self.schedule if game.played]
        self.current_week = 0
        self.game_simulator = game_simulator or GameSimulator()
        self.elo_engine = elo_engine or EloRatingEngine()
        self.default_home_field_advantage = default_home_field_advantage
        self.players_enabled = players_enabled
        self.player_seed = player_seed
        self.player_game_simulator = (
            PlayerGameSimulator(player_seed) if players_enabled else None
        )
        if players_enabled:
            rng = random.Random(player_seed)
            for team in self.teams:
                team.roster = generate_roster(team, rng)
        self._rebuild_team_records()
        if self.games:
            self.current_week = max(game.week for game in self.games)
            self.update_ratings()

    def replace_teams(self, teams: list[Team]) -> None:
        """Replace teams and clear season-specific schedule and results."""
        if len({team.team_id for team in teams}) != len(teams):
            raise ValueError("Team IDs must be unique.")
        self.teams = teams
        self.schedule = []
        self.games = []
        self.current_week = 0
        self.elo_engine = EloRatingEngine()
        if self.players_enabled:
            rng = random.Random(self.player_seed)
            for team in self.teams:
                team.roster = generate_roster(team, rng)

    def set_schedule(self, schedule: list[Game]) -> None:
        """Replace schedule and reset played-game history."""
        team_ids = {team.team_id for team in self.teams}
        for game in schedule:
            if game.home_team.team_id not in team_ids or game.away_team.team_id not in team_ids:
                raise ValueError("Every scheduled team must belong to this season.")
            if game.home_team.team_id == game.away_team.team_id:
                raise ValueError("A team cannot play itself.")
            if game.played:
                raise ValueError("A new schedule cannot contain already-played games.")
        self.schedule = schedule
        self.games = []
        self.current_week = 0
        for team in self.teams:
            self._reset_team_record(team)
            for player in team.roster:
                player.season_stats = PlayerStats()

    def _reset_team_record(self, team: Team) -> None:
        team.wins = team.losses = team.ties = 0
        team.points_for = team.points_against = team.games_played = 0
        team.home_wins = team.home_losses = team.away_wins = team.away_losses = 0
        team.elo_rating = self.elo_engine.initial_rating

    def _rebuild_team_records(self) -> None:
        for team in self.teams:
            self._reset_team_record(team)
        for game in self.games:
            if game.home_score is None or game.away_score is None:
                continue
            self._record_result(game)

    def _record_result(self, game: Game) -> None:
        home, away = game.home_team, game.away_team
        home_score, away_score = game.home_score, game.away_score
        if home_score is None or away_score is None:
            raise ValueError("Played games must include both scores.")
        home.games_played += 1
        away.games_played += 1
        home.points_for += home_score
        home.points_against += away_score
        away.points_for += away_score
        away.points_against += home_score
        if home_score == away_score:
            home.ties += 1
            away.ties += 1
        elif home_score > away_score:
            home.wins += 1
            away.losses += 1
            home.home_wins += 1
            away.away_losses += 1
        else:
            away.wins += 1
            home.losses += 1
            away.away_wins += 1
            home.home_losses += 1

    def play_game(self, game: Game) -> Game:
        """Simulate a scheduled game once, update records and ratings."""
        if game.played:
            raise ValueError("This game has already been played.")
        if game not in self.schedule:
            raise ValueError("Game is not part of this season's schedule.")
        self._simulate_game(game)
        self._record_result(game)
        self.games.append(game)
        self.update_ratings()
        self._advance_completed_week()
        return game

    def _simulate_game(self, game: Game) -> None:
        self.game_simulator.simulate_game(
            game,
            calculate_home_field_advantage(
                self.games, self.default_home_field_advantage
            ),
        )
        if self.player_game_simulator is not None:
            self.player_game_simulator.simulate(game)

    def _advance_completed_week(self) -> None:
        remaining_weeks = [game.week for game in self.schedule if not game.played]
        if not remaining_weeks:
            self.current_week = max((game.week for game in self.schedule), default=self.current_week)
            return
        next_week = min(remaining_weeks)
        self.current_week = max(self.current_week, next_week - 1)

    def play_week(self) -> list[Game]:
        """Simulate all remaining games in the earliest unplayed week."""
        unplayed = [game for game in self.schedule if not game.played]
        if not unplayed:
            return []
        week = min(game.week for game in unplayed)
        played: list[Game] = []
        home_field_adjustment = calculate_home_field_advantage(
            self.games, self.default_home_field_advantage
        )
        for game in [item for item in unplayed if item.week == week]:
            self.game_simulator.simulate_game(game, home_field_adjustment)
            if self.player_game_simulator is not None:
                self.player_game_simulator.simulate(game)
            self._record_result(game)
            self.games.append(game)
            played.append(game)
        self.current_week = week
        self.update_ratings()
        return played

    def play_next_game(self) -> Game | None:
        """Play the next unplayed game in schedule order."""
        game = next((item for item in self.schedule if not item.played), None)
        return self.play_game(game) if game else None

    def play_full_season(self) -> list[Game]:
        """Simulate all remaining games, updating ratings after each week."""
        played: list[Game] = []
        while True:
            week_games = self.play_week()
            if not week_games:
                break
            played.extend(week_games)
        return played

    def update_ratings(self) -> None:
        """Refresh component ratings and blended overall rating."""
        if not self.teams:
            return
        update_team_metrics(self.teams)
        self.elo_engine.calculate_elo(self.teams, self.games)
        simple_engine = SimpleRatingEngine(self.teams)
        sos_engine = SOSRatingEngine(self.games)
        for team in self.teams:
            team.sos_rating = sos_engine.calculate_team_rating(team)
        ensemble = EnsembleRatingEngine(
            self.teams, self.games, simple_engine, self.elo_engine, sos_engine
        )
        for team in self.teams:
            team.final_rating = ensemble.calculate_team_rating(team)

    def generate_standings(self) -> Standings:
        """Return current standings."""
        return Standings.from_teams(self.teams)

    def export_results(self, directory: str | Path) -> dict[str, Path]:
        """Export standings, ratings, and game logs to a directory."""
        from FootballSimulator.exports.csv_exporter import CSVExporter

        destination = Path(directory)
        exporter = CSVExporter()
        paths = {
            "standings": destination / "standings.csv",
            "ratings": destination / "ratings.csv",
            "games": destination / "games.csv",
        }
        exporter.export_standings(self.generate_standings(), paths["standings"])
        exporter.export_ratings(self.teams, paths["ratings"])
        exporter.export_game_logs(self.schedule, paths["games"])
        if self.players_enabled:
            paths.update(
                exporter.export_player_results(self.teams, self.schedule, destination)
            )
        return paths
