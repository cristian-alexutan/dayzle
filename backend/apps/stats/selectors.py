"""Read queries for the stats app: badges, streaks and per-game stats.

Streaks and stats are worked out from the player's results each time they are read, so every
finished game counts, including those played before this was added.
"""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime

from django.db.models import Avg, Count, F, Func, IntegerField, Max, Min, Q

from apps.common.time import today_in_romania
from apps.puzzles.models import Game
from apps.results.models import GameResult
from apps.results.selectors import user_results

from . import rules
from .models import BadgeDefinition, UserBadge

# Trivia keeps its score in half points (``games.trivia.rules.SCORE_SCALE``); stats reads only
# results, not the games, so the scale is repeated here.
TRIVIA_SCORE_SCALE = 2
# Grupuri's best score: every group found without a mistake (``games.groups.rules.MAX_SCORE``).
GROUPS_MAX_SCORE = 100


@dataclass(frozen=True)
class BadgeStatus:
    """A badge as one player sees it: its rule, and whether and how far they have earned it."""

    key: str
    name: str
    rule: str
    levels: list[int]
    earned: bool
    level: int
    awarded_at: datetime | None


def list_badges(user) -> list[BadgeStatus]:
    """Every badge, with the user's progress on it (not earned ones have level 0)."""
    owned = {item.badge_id: item for item in UserBadge.objects.filter(user=user)}
    statuses = []
    for badge in BadgeDefinition.objects.all():
        item = owned.get(badge.pk)
        statuses.append(
            BadgeStatus(
                key=badge.key,
                name=badge.name,
                rule=badge.rule,
                levels=badge.levels,
                earned=item is not None,
                level=item.level if item else 0,
                awarded_at=item.awarded_at if item else None,
            )
        )
    return statuses


def badges_earned_in(user, game: str, day) -> list[UserBadge]:
    """The badges (and level-ups) earned by the user's finished game of this puzzle."""
    result = user_results(user).filter(daily_puzzle__game=game, daily_puzzle__date=day)
    return list(UserBadge.objects.filter(user=user, result__in=result).select_related("badge"))


@dataclass(frozen=True)
class StreakValue:
    current: int = 0
    best: int = 0


@dataclass(frozen=True)
class UserStreaks:
    """The platform streak and one streak per game, keyed by game (``puzzles.models.Game``)."""

    platform: StreakValue
    games: dict[str, StreakValue]


def _streak(days: set[date], today: date) -> StreakValue:
    return StreakValue(current=rules.current_streak(days, today), best=rules.best_streak(days))


def get_user_streaks(user) -> UserStreaks:
    """The user's platform streak (days with any daily game finished) and per-game streaks.

    Like the Streak badge, only daily puzzles played on their own day count, not archive games.
    Solved, failed and given-up games all count as finished.
    """
    today = today_in_romania()
    finished = (
        user_results(user)
        .filter(is_archive=False, status=GameResult.Status.COMPLETED)
        .values_list("daily_puzzle__game", "daily_puzzle__date")
        .distinct()
    )
    days_by_game: dict[str, set[date]] = defaultdict(set)
    for game, day in finished:
        days_by_game[game].add(day)
    every_day = set().union(*days_by_game.values())
    return UserStreaks(
        platform=_streak(every_day, today),
        games={game: _streak(days_by_game[game], today) for game in Game.values},
    )


@dataclass(frozen=True)
class WordStats:
    played: int = 0
    win_rate: int | None = None
    avg_attempts: float | None = None


@dataclass(frozen=True)
class LogicStats:
    played: int = 0
    avg_solve_ms: int | None = None
    best_solve_ms: int | None = None


@dataclass(frozen=True)
class MathStats:
    played: int = 0
    avg_score: float | None = None
    exact_solves: int = 0


@dataclass(frozen=True)
class TriviaStats:
    played: int = 0
    avg_score: float | None = None
    perfect_quizzes: int = 0


@dataclass(frozen=True)
class GeoStats:
    played: int = 0
    avg_score: float | None = None
    best_score: int | None = None


@dataclass(frozen=True)
class GroupsStats:
    played: int = 0
    win_rate: int | None = None
    perfect_games: int = 0


@dataclass(frozen=True)
class UserGameStats:
    """The stats of every game; a game never played has ``played`` 0 and no averages."""

    word: WordStats
    logic: LogicStats
    math: MathStats
    trivia: TriviaStats
    geo: GeoStats
    groups: GroupsStats


def _rounded(value: float | None, scale: int = 1) -> float | None:
    """``value`` (divided by ``scale``) to one decimal, or None with nothing to average."""
    return None if value is None else round(value / scale, 1)


def get_user_game_stats(user) -> UserGameStats:
    """The user's stats for every game, over every finished game.

    Daily and archive games count, and so do failed and given-up ones, with the ``score`` and
    ``solved`` their game gave them. Word attempts and Logic solve times are averaged over
    solved games only: a given-up Logic game has no solve time.
    """
    solved = Q(solved=True)
    perfect_groups = Q(daily_puzzle__game=Game.GROUPS, score=GROUPS_MAX_SCORE)
    guesses = Func(
        F("details__guesses"), function="jsonb_array_length", output_field=IntegerField()
    )
    rows = (
        user_results(user)
        .filter(status=GameResult.Status.COMPLETED)
        .order_by()
        .values("daily_puzzle__game")
        .annotate(
            played=Count("pk"),
            solved_count=Count("pk", filter=solved),
            avg_score=Avg("score"),
            best_score=Max("score"),
            avg_solve_ms=Avg("duration_ms", filter=solved),
            best_solve_ms=Min("duration_ms", filter=solved),
            avg_attempts=Avg(guesses, filter=solved & Q(daily_puzzle__game=Game.WORD)),
            perfect_count=Count("pk", filter=perfect_groups),
        )
    )
    by_game = {row["daily_puzzle__game"]: row for row in rows}
    word, logic, math, trivia, geo, groups = (
        by_game.get(game)
        for game in (Game.WORD, Game.LOGIC, Game.MATH, Game.TRIVIA, Game.GEO, Game.GROUPS)
    )
    return UserGameStats(
        word=WordStats(
            played=word["played"],
            win_rate=round(100 * word["solved_count"] / word["played"]),
            avg_attempts=_rounded(word["avg_attempts"]),
        )
        if word
        else WordStats(),
        # Logic's score comes from its time: the solve times say the same, so it isn't used.
        logic=LogicStats(
            played=logic["played"],
            avg_solve_ms=None if logic["avg_solve_ms"] is None else round(logic["avg_solve_ms"]),
            best_solve_ms=logic["best_solve_ms"],
        )
        if logic
        else LogicStats(),
        math=MathStats(
            played=math["played"],
            avg_score=_rounded(math["avg_score"]),
            exact_solves=math["solved_count"],
        )
        if math
        else MathStats(),
        trivia=TriviaStats(
            played=trivia["played"],
            avg_score=_rounded(trivia["avg_score"], TRIVIA_SCORE_SCALE),
            perfect_quizzes=trivia["solved_count"],
        )
        if trivia
        else TriviaStats(),
        geo=GeoStats(
            played=geo["played"],
            avg_score=_rounded(geo["avg_score"]),
            best_score=geo["best_score"],
        )
        if geo
        else GeoStats(),
        groups=GroupsStats(
            played=groups["played"],
            win_rate=round(100 * groups["solved_count"] / groups["played"]),
            perfect_games=groups["perfect_count"],
        )
        if groups
        else GroupsStats(),
    )
