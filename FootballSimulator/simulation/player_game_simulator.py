"""Play-by-play and player box-score simulation."""

import random

from FootballSimulator.models.game import Game
from FootballSimulator.models.player import Player, PlayerGameStats, PlayerStats, PlayByPlay
from FootballSimulator.models.team import Team


class PlayerGameSimulator:
    """Generate rating-driven plays and per-player game statistics."""

    def __init__(self, seed: int | None = None) -> None:
        self.rng = random.Random(seed)

    def simulate(self, game: Game) -> None:
        """Populate a played game's play log and player stat lines."""
        teams = (game.home_team, game.away_team)
        if any(len(team.roster) != 32 for team in teams):
            raise ValueError("Player simulation requires a 32-player roster for each team.")
        if game.home_score is None or game.away_score is None:
            raise ValueError("Player simulation requires a completed game score.")

        box_scores = {
            player.player_id: PlayerGameStats(player)
            for team in teams
            for player in team.roster
        }
        team_stats = {
            team.team_id: [box_scores[player.player_id] for player in team.roster]
            for team in teams
        }
        active = {
            player.player_id: True
            for team in teams
            for player in team.roster
        }
        game.plays.clear()
        game.player_stats.clear()
        play_number = 0
        drive_number = 0

        for possession in range(10):
            for offense, defense in (
                (game.home_team, game.away_team),
                (game.away_team, game.home_team),
            ):
                drive_number += 1
                score = game.home_score if offense is game.home_team else game.away_score
                scoring_plays = self._score_chunks(score)[possession:possession + 1]
                scoring_points = scoring_plays[0] if scoring_plays else 0
                play_count = self.rng.randint(3, 5)
                turnover = False
                for _ in range(play_count):
                    play_number += 1
                    play = self._simulate_scrimmage_play(
                        game.week,
                        play_number,
                        drive_number,
                        offense,
                        defense,
                        team_stats,
                        active,
                    )
                    game.plays.append(play)
                    if play.result == "interception":
                        turnover = True
                        break
                if scoring_points:
                    play_number += 1
                    scoring_play = self._simulate_scoring_play(
                        game.week,
                        play_number,
                        drive_number,
                        offense,
                        defense,
                        scoring_points,
                        team_stats,
                        active,
                    )
                    game.plays.append(scoring_play)
                elif not turnover:
                    play_number += 1
                    game.plays.append(
                        PlayByPlay(
                            week=game.week,
                            play_number=play_number,
                            drive=drive_number,
                            offense_team_id=offense.team_id,
                            defense_team_id=defense.team_id,
                            play_type="punt",
                            result="punt",
                        )
                    )

        for team in teams:
            for line in team_stats[team.team_id]:
                line.player.season_stats.add(line.stats)
                game.player_stats.append(line)

    @staticmethod
    def _score_chunks(score: int) -> list[int]:
        chunks: list[int] = []
        remaining = score
        for value in (8, 7, 6, 3, 2, 1):
            while remaining >= value:
                chunks.append(value)
                remaining -= value
        return chunks

    def _choose(
        self,
        team: Team,
        positions: tuple[str, ...],
        rating: str,
        active: dict[str, bool],
    ) -> Player:
        candidates = [
            player
            for player in team.roster
            if player.position in positions and active[player.player_id]
        ]
        if not candidates:
            candidates = [
                player for player in team.roster if player.position in positions
            ]
        weights = [max(1.0, getattr(player, rating)) for player in candidates]
        return self.rng.choices(candidates, weights=weights, k=1)[0]

    @staticmethod
    def _credit(
        team_stats: dict[str, list[PlayerGameStats]],
        player: Player,
        stat: str,
        amount: int = 1,
    ) -> None:
        line = next(
            row for row in team_stats[player.team_id]
            if row.player.player_id == player.player_id
        )
        setattr(line.stats, stat, getattr(line.stats, stat) + amount)

    def _maybe_injure(
        self,
        players: list[Player],
        active: dict[str, bool],
        team_stats: dict[str, list[PlayerGameStats]],
    ) -> Player | None:
        for player in players:
            chance = 0.001 + (100 - player.durability_rating) * 0.00005
            if active[player.player_id] and self.rng.random() < chance:
                active[player.player_id] = False
                self._credit(team_stats, player, "injuries")
                return player
        return None

    def _simulate_scrimmage_play(
        self,
        week: int,
        play_number: int,
        drive: int,
        offense: Team,
        defense: Team,
        team_stats: dict[str, list[PlayerGameStats]],
        active: dict[str, bool],
    ) -> PlayByPlay:
        defender = self._choose(defense, ("DL", "LB"), "defense_rating", active)
        if self.rng.random() < 0.58:
            passer = self._choose(offense, ("QB",), "passing_rating", active)
            receiver = self._choose(offense, ("WR", "TE", "RB"), "receiving_rating", active)
            coverage = self._choose(defense, ("CB", "S", "LB"), "defense_rating", active)
            sack_chance = 0.035 + (defender.defense_rating - 70) * 0.001
            if self.rng.random() < max(0.01, min(0.12, sack_chance)):
                self._credit(team_stats, defender, "sacks")
                self._credit(team_stats, defender, "tackles")
                injured = self._maybe_injure([passer, defender], active, team_stats)
                return PlayByPlay(
                    week, play_number, drive, offense.team_id, defense.team_id,
                    "pass", passer.player_id, defender_id=defender.player_id,
                    yards=-self.rng.randint(1, 10), result="sack",
                    injured_player_id=injured.player_id if injured else "",
                )

            self._credit(team_stats, passer, "passing_attempts")
            self._credit(team_stats, receiver, "targets")
            defense_rating = coverage.defense_rating
            completion_chance = (
                0.60
                + (passer.passing_rating - 70) * 0.003
                + (receiver.receiving_rating - 70) * 0.002
                - (coverage.defense_rating - 70) * 0.002
            )
            completed = self.rng.random() < max(0.25, min(0.82, completion_chance))
            if not completed:
                interception_chance = max(
                    0.005, min(0.12, 0.025 + (defense_rating - 70) * 0.0015)
                )
                intercepted = self.rng.random() < interception_chance
                if intercepted:
                    self._credit(team_stats, passer, "interceptions")
                    self._credit(team_stats, coverage, "interceptions")
                elif self.rng.random() < 0.65:
                    self._credit(team_stats, coverage, "passes_defended")
                injured = self._maybe_injure(
                    [passer, receiver, coverage], active, team_stats
                )
                return PlayByPlay(
                    week, play_number, drive, offense.team_id, defense.team_id,
                    "pass", passer.player_id, receiver.player_id,
                    coverage.player_id,
                    result="interception" if intercepted else "incomplete",
                    injured_player_id=injured.player_id if injured else "",
                )

            yards = max(
                0,
                min(
                    50,
                    round(self.rng.gauss(
                        9.0 + (receiver.receiving_rating - 70) * 0.12,
                        5.5,
                    )),
                ),
            )
            yac = self.rng.randint(0, min(yards, 12))
            self._credit(team_stats, passer, "completions")
            self._credit(team_stats, passer, "passing_yards", yards)
            self._credit(team_stats, receiver, "receptions")
            self._credit(team_stats, receiver, "receiving_yards", yards)
            self._credit(team_stats, receiver, "yac", yac)
            self._credit(team_stats, coverage, "tackles")
            injured = self._maybe_injure(
                [passer, receiver, coverage], active, team_stats
            )
            return PlayByPlay(
                week, play_number, drive, offense.team_id, defense.team_id,
                "pass", passer.player_id, receiver.player_id, coverage.player_id,
                yards, True, result="complete",
                injured_player_id=injured.player_id if injured else "",
            )

        runner = self._choose(offense, ("RB", "QB"), "rushing_rating", active)
        yards = max(
            -5,
            min(
                30,
                round(self.rng.gauss(
                    4.5 + (runner.rushing_rating - 70) * 0.10
                    - (defender.defense_rating - 70) * 0.04,
                    4.0,
                )),
            ),
        )
        self._credit(team_stats, runner, "rushing_yards", yards)
        self._credit(team_stats, defender, "tackles")
        injured = self._maybe_injure([runner, defender], active, team_stats)
        return PlayByPlay(
            week, play_number, drive, offense.team_id, defense.team_id,
            "run", receiver_id=runner.player_id, defender_id=defender.player_id,
            yards=yards, result="run",
            injured_player_id=injured.player_id if injured else "",
        )

    def _simulate_scoring_play(
        self,
        week: int,
        play_number: int,
        drive: int,
        offense: Team,
        defense: Team,
        points: int,
        team_stats: dict[str, list[PlayerGameStats]],
        active: dict[str, bool],
    ) -> PlayByPlay:
        if points == 3:
            return PlayByPlay(
                week, play_number, drive, offense.team_id, defense.team_id,
                "field_goal", points=points, result="field goal",
            )
        if points == 2:
            return PlayByPlay(
                week, play_number, drive, offense.team_id, defense.team_id,
                "safety", points=points, result="safety",
            )
        if points == 1:
            return PlayByPlay(
                week, play_number, drive, offense.team_id, defense.team_id,
                "conversion", points=points, result="extra point",
            )

        if self.rng.random() < 0.58:
            passer = self._choose(offense, ("QB",), "passing_rating", active)
            receiver = self._choose(offense, ("WR", "TE", "RB"), "receiving_rating", active)
            self._credit(team_stats, passer, "passing_attempts")
            self._credit(team_stats, passer, "completions")
            self._credit(team_stats, passer, "passing_yards", 5)
            self._credit(team_stats, passer, "touchdowns")
            self._credit(team_stats, receiver, "targets")
            self._credit(team_stats, receiver, "receptions")
            self._credit(team_stats, receiver, "receiving_yards", 5)
            self._credit(team_stats, receiver, "yac", 2)
            self._credit(team_stats, receiver, "touchdowns")
            injured = self._maybe_injure([passer, receiver], active, team_stats)
            return PlayByPlay(
                week, play_number, drive, offense.team_id, defense.team_id,
                "pass", passer.player_id, receiver.player_id,
                yards=5, completed=True, points=points, result="touchdown pass",
                injured_player_id=injured.player_id if injured else "",
            )
        runner = self._choose(offense, ("RB", "QB"), "rushing_rating", active)
        self._credit(team_stats, runner, "rushing_yards", 1)
        self._credit(team_stats, runner, "touchdowns")
        injured = self._maybe_injure([runner], active, team_stats)
        return PlayByPlay(
            week, play_number, drive, offense.team_id, defense.team_id,
            "run", receiver_id=runner.player_id, yards=1, points=points,
            result="rushing touchdown",
            injured_player_id=injured.player_id if injured else "",
        )
