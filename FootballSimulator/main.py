"""Launch the GUI or run a complete season from the command line."""

import argparse
import json
from pathlib import Path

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
    )
    if arguments.simulate:
        season.play_full_season()
        paths = season.export_results(arguments.output)
        print(f"Season complete: {len(season.games)} games played.")
        for name, path in paths.items():
            print(f"{name}: {path}")
        return

    from FootballSimulator.gui.app import launch_app

    launch_app(season)


if __name__ == "__main__":
    main()
