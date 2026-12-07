"""Human-readable season summary reports."""

from FootballSimulator.analytics.strength_of_schedule import average_opponent_rating
from FootballSimulator.models.game import Game
from FootballSimulator.models.team import Team


class ReportGenerator:
    """Create concise summaries from season teams and games."""

    def generate_summary(self, teams: list[Team], games: list[Game]) -> dict[str, object]:
        """Return leaders, schedule extremes, and rating/record outliers."""
        if not teams:
            return {
                "top_teams": [], "worst_teams": [], "best_offense": None,
                "best_defense": None, "hardest_schedule": None, "easiest_schedule": None,
                "most_overrated": None, "most_underrated": None,
            }
        by_sos = {team.team_id: average_opponent_rating(team, games) for team in teams}
        rated = sorted(teams, key=lambda team: team.final_rating, reverse=True)
        performance = sorted(teams, key=lambda team: team.win_percentage, reverse=True)
        over_under = sorted(
            teams,
            key=lambda team: team.final_rating - team.win_percentage * 100,
            reverse=True,
        )
        return {
            "top_teams": rated[:5],
            "worst_teams": list(reversed(rated[-5:])),
            "best_offense": max(teams, key=lambda team: team.offensive_rating),
            "best_defense": max(teams, key=lambda team: team.defensive_rating),
            "hardest_schedule": max(teams, key=lambda team: by_sos[team.team_id]),
            "easiest_schedule": min(teams, key=lambda team: by_sos[team.team_id]),
            "most_overrated": over_under[0],
            "most_underrated": over_under[-1],
            "schedule_ratings": by_sos,
            "record_leader": performance[0],
        }

    def render_text(self, teams: list[Team], games: list[Game]) -> str:
        """Format the summary as plain text."""
        summary = self.generate_summary(teams, games)
        lines = ["Season Summary"]
        for label in (
            "best_offense", "best_defense", "hardest_schedule", "easiest_schedule",
            "most_overrated", "most_underrated",
        ):
            team = summary[label]
            name = team.team_name if isinstance(team, Team) else "N/A"
            lines.append(f"{label.replace('_', ' ').title()}: {name}")
        return "\n".join(lines)
