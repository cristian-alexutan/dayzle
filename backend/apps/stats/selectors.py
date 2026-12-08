"""Read queries for the stats app."""

from dataclasses import dataclass
from datetime import date, timedelta

from apps.common.time import today_in_romania
from apps.puzzles.models import Game

from .models import PLATFORM, GameStats, Streak

# Trivia keeps its score in half points (``games.trivia.rules.SCORE_SCALE``); stats reads only
# results, not the games, so the scale is repeated here.
TRIVIA_SCORE_SCALE = 2


@dataclass(frozen=True)
class StreakValue:
    current: int = 0
    best: int = 0


@dataclass(frozen=True)
class UserStreaks:
    """The platform streak and one streak per game, keyed by game (``puzzles.models.Game``)."""

    platform: StreakValue
    games: dict[str, StreakValue]


def current_value(streak: Streak, today: date) -> int:
    """The streak's current value on ``today``.

    Today isn't over, so a streak whose last day was yesterday still runs: it only breaks once
    a whole day goes by without a counted game.
    """
    if streak.last_day is None or streak.last_day < today - timedelta(days=1):
        return 0
    return streak.current


def get_user_streaks(user) -> UserStreaks:
    """The user's platform streak and per-game streaks; 0 and 0 for any never started."""
    today = today_in_romania()
    values = {
        streak.game: StreakValue(current=current_value(streak, today), best=streak.best)
        for streak in Streak.objects.filter(user=user)
    }
    return UserStreaks(
        platform=values.get(PLATFORM, StreakValue()),
        games={game: values.get(game, StreakValue()) for game in Game.values},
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
class UserGameStats:
    """The stats of every game; a game never played has ``played`` 0 and no averages."""

    word: WordStats
    logic: LogicStats
    math: MathStats
    trivia: TriviaStats
    geo: GeoStats


def _average(total: int, count: int, scale: int = 1) -> float | None:
    """``total / count`` (divided by ``scale``) to one decimal, or None with nothing counted."""
    return round(total / count / scale, 1) if count else None


def get_user_game_stats(user) -> UserGameStats:
    """The user's stats for all five games, from the totals in ``GameStats``.

    Daily and archive games, failed and given-up ones included, are all in ``played``; what
    a given-up game adds to the rest is decided by its game (see ``services.record_game_stats``).
    """
    stats = {row.game: row for row in GameStats.objects.filter(user=user)}
    word, logic, math, trivia, geo = (
        stats.get(game) for game in (Game.WORD, Game.LOGIC, Game.MATH, Game.TRIVIA, Game.GEO)
    )
    return UserGameStats(
        word=WordStats(
            played=word.played,
            win_rate=round(100 * word.solved / word.played),
            avg_attempts=_average(word.measure_total, word.measure_count),
        )
        if word and word.played
        else WordStats(),
        # Logic's score comes from its time and is set after the game is recorded: not used.
        logic=LogicStats(
            played=logic.played,
            avg_solve_ms=round(logic.measure_total / logic.measure_count)
            if logic.measure_count
            else None,
            best_solve_ms=logic.measure_best,
        )
        if logic and logic.played
        else LogicStats(),
        math=MathStats(
            played=math.played,
            avg_score=_average(math.score_total, math.played),
            exact_solves=math.solved,
        )
        if math and math.played
        else MathStats(),
        trivia=TriviaStats(
            played=trivia.played,
            avg_score=_average(trivia.score_total, trivia.played, TRIVIA_SCORE_SCALE),
            perfect_quizzes=trivia.solved,
        )
        if trivia and trivia.played
        else TriviaStats(),
        geo=GeoStats(
            played=geo.played,
            avg_score=_average(geo.score_total, geo.played),
            best_score=geo.score_best,
        )
        if geo and geo.played
        else GeoStats(),
    )
