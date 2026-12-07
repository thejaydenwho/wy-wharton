"""Launch the GUI or run a complete season from the command line."""

import argparse
import json
from pathlib import Path
from tkinter import TclError

from FootballSimulator.exports.csv_exporter import CSVExporter
from FootballSimulator.importers.random_generator import generate_random_schedule, generate_teams
from FootballSimulator.models.season import Season
from FootballSimulator.ratings.elo_rating import EloRatingEngine
from FootballSimulator.simulation.game_simulator import GameSimulator


def main() -> None:
    parser = argparse.ArgumentParser(description="Football analytics and season simulator")
    parser.add_argument("--simulate", action="store_true", help="simulate and export a full season")
    parser.add_argument("--teams", type=int, default=None, help="number of generated teams")
    parser.add_argument("--seed", type=int, default=None, help="random seed for reproducibility")
    parser.add_argument("--output", default="output", help="directory for exported CSV files")
    parser.add_argument(
        "--players",
        action="store_true",
        help="enable 32-player rosters, play-by-play, and player statistics",
    )
    arguments = parser.parse_args()

    config_path = Path(__file__).parent / "data" / "config.json"
    with config_path.open(encoding="utf-8") as file:
        config = json.load(file)
    team_count = (
        arguments.teams if arguments.teams is not None else int(config.get("team_count", 32))
    )
    teams = generate_teams(team_count, seed=arguments.seed)
    simulator = GameSimulator(
        baseline_points=float(config.get("baseline_points", 21.5)),
        score_std_dev=float(config.get("score_standard_deviation", 7.0)),
        seed=arguments.seed,
    )
    elo_engine = EloRatingEngine(
        initial_rating=float(config.get("initial_elo", 1500)),
        k_factor=float(config.get("elo_k_factor", 20)),
    )
    season = Season(
        teams,
        generate_random_schedule(teams, seed=arguments.seed),
        simulator,
        elo_engine,
        float(config.get("home_field_advantage", 2.5)),
        players_enabled=arguments.players,
        player_seed=arguments.seed + 1 if arguments.seed is not None else None,
    )
    if arguments.simulate:
        CSVExporter.clear_results(arguments.output)
        season.play_full_season()
        paths = season.export_results(arguments.output)
        print(f"Season complete: {len(season.games)} games played.")
        for name, path in paths.items():
            print(f"{name}: {path}")
        return

    from FootballSimulator.gui.app import launch_app

    try:
        launch_app(season)
    except TclError as error:
        display_error = str(error).casefold()
        if not any(
            message in display_error
            for message in (
                "no display name",
                "couldn't connect to display",
                "cannot connect to display",
            )
        ):
            raise
        parser.error(
            "Cannot open the desktop GUI because no graphical display is available. "
            "Run this command in a desktop session or with X forwarding, or use "
            "`--simulate` to run a season and export CSV results without a GUI."
        )


if __name__ == "__main__":
    main()
