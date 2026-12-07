# Football Simulator

`FootballSimulator/` is a modular Python football analytics and season simulation
application. It includes team and game models, full round-robin scheduling,
weekly/full-season simulation, simple/Elo/SOS/ensemble ratings, CSV import/export,
summary reports, and a Tkinter desktop interface.

Run the desktop application from the repository root:

```bash
python -m FootballSimulator.main
```

Simulate a reproducible season and export standings, ratings, and game logs:

```bash
python -m FootballSimulator.main --simulate --teams 32 --seed 7 --output output
```

Enable player play-by-play and stats by adding `--players`:

```bash
python -m FootballSimulator.main --simulate --teams 32 --seed 7 --output output --players
```

Player mode generates 32-player positional rosters for each team and exports
`players.csv`, `player_game_stats.csv`, and `plays.csv` alongside the team CSVs.
The same player simulation is used for individual games, weeks, and full seasons;
the desktop app's **Export CSVs** button exports its current results.

The previous `games.csv`, `ratings.csv`, and `standings.csv` in the output
directory are cleared before each full-season simulation.

Run the focused test suite:

```bash
python -m unittest discover -s FootballSimulator/tests
```

Team CSV files require `team_id,team_name`; schedule files require
`week,home_team,away_team`. Game logs additionally support `home_score`,
`away_score`, and `played`. See `FootballSimulator/data/` for starter files and
configuration defaults.