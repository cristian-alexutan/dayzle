"""The badges: what each one is called, its rule, and how many levels it has.

``levels`` are the thresholds of a badge with several levels (a streak of 7, 30 and 100 days);
a badge without levels is earned once. ``sync_definitions`` copies this list to the database
after every migration, so the code is the single source of truth.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class BadgeSpec:
    key: str
    name: str
    rule: str
    levels: tuple[int, ...] = ()
    game: str | None = None

    @property
    def max_level(self) -> int:
        return len(self.levels) or 1


BADGES: tuple[BadgeSpec, ...] = (
    BadgeSpec(
        "streak",
        "Streak",
        "Finish a daily game on 7, 30 and 100 days in a row.",
        levels=(7, 30, 100),
    ),
    BadgeSpec(
        "regular",
        "Regular",
        "Finish 10, 50 and 100 games.",
        levels=(10, 50, 100),
    ),
    BadgeSpec("completionist", "Completionist", "Finish all 6 games on the same day."),
    BadgeSpec("first_try", "First try", "Solve the Word game with 1 guess.", game="word"),
    BadgeSpec("perfect_quiz", "Perfect quiz", "Score 5 out of 5 in Trivia.", game="trivia"),
    BadgeSpec("flawless", "Flawless", "Solve the Logic game with 0 mistakes.", game="logic"),
    BadgeSpec("on_target", "On target", "Reach the target exactly in the Math game.", game="math"),
    BadgeSpec("bullseye", "Bullseye", "Score 1000 in a Geo round.", game="geo"),
    BadgeSpec(
        "clean_sweep",
        "Clean sweep",
        "Find all 4 groups in Grupuri with no mistakes.",
        game="groups",
    ),
)

BADGES_BY_KEY = {badge.key: badge for badge in BADGES}
