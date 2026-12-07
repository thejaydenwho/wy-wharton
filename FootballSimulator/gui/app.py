"""Tkinter desktop UI; season and simulation logic live outside the GUI."""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from FootballSimulator.importers.csv_importer import CSVImporter
from FootballSimulator.importers.random_generator import generate_random_schedule, generate_teams
from FootballSimulator.models.season import Season
from FootballSimulator.simulation.season_simulator import SeasonSimulator


class FootballSimulatorApp:
    """Basic desktop interface for importing, simulating, and viewing a season."""

    def __init__(self, root: tk.Tk, season: Season | None = None) -> None:
        self.root = root
        self.season = season or Season(generate_teams())
        self.simulator = SeasonSimulator(self.season)
        self.importer = CSVImporter()
        self.root.title("Football Simulator")
        self.root.geometry("920x600")
        self._build_ui()
        if not self.season.schedule and self.season.teams:
            self.season.set_schedule(generate_random_schedule(self.season.teams))
        self.refresh_tables()

    def _build_ui(self) -> None:
        toolbar = ttk.Frame(self.root, padding=8)
        toolbar.pack(fill=tk.X)
        actions = (
            ("Import Teams", self.import_teams),
            ("Import Schedule", self.import_schedule),
            ("Generate Teams", self.generate_teams),
            ("Generate Schedule", self.generate_schedule),
            ("Simulate Week", self.simulate_week),
            ("Simulate Season", self.simulate_season),
            ("Export CSVs", self.export_results),
        )
        for label, command in actions:
            ttk.Button(toolbar, text=label, command=command).pack(side=tk.LEFT, padx=3)

        notebook = ttk.Notebook(self.root)
        notebook.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        self.tables: dict[str, ttk.Treeview] = {}
        self.tables["standings"] = self._make_table(
            notebook, "Standings",
            ("rank", "team", "record", "points", "rating"),
            ("Rank", "Team", "W-L-T", "PF-PA", "Rating"),
        )
        self.tables["ratings"] = self._make_table(
            notebook, "Ratings",
            ("team", "offense", "defense", "elo", "sos", "overall"),
            ("Team", "Offense", "Defense", "Elo", "SOS", "Overall"),
        )
        self.tables["games"] = self._make_table(
            notebook, "Game Results",
            ("week", "home", "score", "away", "status"),
            ("Week", "Home", "Score", "Away", "Status"),
        )
        self.status = tk.StringVar(value="Ready")
        ttk.Label(self.root, textvariable=self.status, anchor=tk.W, padding=6).pack(fill=tk.X)

    @staticmethod
    def _make_table(
        notebook: ttk.Notebook,
        title: str,
        columns: tuple[str, ...],
        headings: tuple[str, ...],
    ) -> ttk.Treeview:
        frame = ttk.Frame(notebook)
        table = ttk.Treeview(frame, columns=columns, show="headings")
        for column, heading in zip(columns, headings):
            table.heading(column, text=heading)
            table.column(column, width=140, anchor=tk.CENTER)
        scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=table.yview)
        table.configure(yscrollcommand=scrollbar.set)
        table.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        notebook.add(frame, text=title)
        return table

    def import_teams(self) -> None:
        path = filedialog.askopenfilename(
            title="Import teams", filetypes=(("CSV files", "*.csv"), ("All files", "*.*"))
        )
        if not path:
            return
        try:
            self.season.replace_teams(self.importer.load_teams(path))
            self.status.set(f"Imported {len(self.season.teams)} teams")
            self.refresh_tables()
        except (OSError, ValueError) as error:
            messagebox.showerror("Import failed", str(error))

    def generate_teams(self) -> None:
        self.season.replace_teams(generate_teams())
        self.status.set(f"Generated {len(self.season.teams)} teams")
        self.refresh_tables()

    def import_schedule(self) -> None:
        if len(self.season.teams) < 2:
            messagebox.showwarning("Teams required", "Import or generate teams first.")
            return
        path = filedialog.askopenfilename(
            title="Import schedule", filetypes=(("CSV files", "*.csv"), ("All files", "*.*"))
        )
        if not path:
            return
        try:
            schedule = self.importer.load_schedule(path, self.season.teams)
            self.season.set_schedule(schedule)
            self.status.set(f"Imported {len(schedule)} scheduled games")
            self.refresh_tables()
        except (OSError, ValueError) as error:
            messagebox.showerror("Import failed", str(error))

    def generate_schedule(self) -> None:
        if len(self.season.teams) < 2:
            messagebox.showwarning("Teams required", "Import or generate at least two teams.")
            return
        self.season.set_schedule(generate_random_schedule(self.season.teams))
        self.status.set(f"Generated {len(self.season.schedule)} games")
        self.refresh_tables()

    def simulate_week(self) -> None:
        try:
            games = self.simulator.simulate_week()
            self.status.set(f"Simulated {len(games)} games in week {self.season.current_week}")
            self.refresh_tables()
        except ValueError as error:
            messagebox.showerror("Simulation failed", str(error))

    def export_results(self) -> None:
        directory = filedialog.askdirectory(title="Export season results")
        if not directory:
            return
        try:
            paths = self.season.export_results(directory)
            self.status.set(f"Exported {len(paths)} CSV files to {directory}")
        except OSError as error:
            messagebox.showerror("Export failed", str(error))

    def simulate_season(self) -> None:
        try:
            games = self.simulator.simulate_season()
            self.status.set(f"Simulated {len(games)} games; season complete")
            self.refresh_tables()
        except ValueError as error:
            messagebox.showerror("Simulation failed", str(error))

    def refresh_tables(self) -> None:
        for table in self.tables.values():
            table.delete(*table.get_children())
        for entry in self.season.generate_standings().entries:
            team = entry.team
            self.tables["standings"].insert(
                "", tk.END,
                values=(
                    entry.rank,
                    team.team_name,
                    f"{team.wins}-{team.losses}-{team.ties}",
                    f"{team.points_for}-{team.points_against}",
                    f"{team.final_rating:.1f}",
                ),
            )
            self.tables["ratings"].insert(
                "", tk.END,
                values=(
                    team.team_name,
                    f"{team.offensive_rating:.1f}",
                    f"{team.defensive_rating:.1f}",
                    f"{team.elo_rating:.0f}",
                    f"{team.sos_rating:.1f}",
                    f"{team.final_rating:.1f}",
                ),
            )
        for game in sorted(self.season.schedule, key=lambda item: (item.week, item.home_team.team_id)):
            score = (
                f"{game.home_score}-{game.away_score}"
                if game.played else "—"
            )
            self.tables["games"].insert(
                "", tk.END,
                values=(
                    game.week, game.home_team.team_name, score, game.away_team.team_name,
                    "Final" if game.played else "Scheduled",
                ),
            )


def launch_app(season: Season | None = None) -> None:
    """Start the desktop application."""
    root = tk.Tk()
    FootballSimulatorApp(root, season)
    root.mainloop()
