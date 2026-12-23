"""Database models for the Grupuri game app."""

from django.db import models

from apps.common.models import TimeStampedModel
from apps.puzzles.models import DailyPuzzle, Game

from . import rules


class GroupsPuzzle(TimeStampedModel):
    """One day's board: its 4 groups (``groups``) of 4 words each."""

    daily_puzzle = models.OneToOneField(
        DailyPuzzle,
        on_delete=models.CASCADE,
        related_name="groups",
        limit_choices_to={"game": Game.GROUPS},
    )

    def __str__(self) -> str:
        return str(self.daily_puzzle)


class Group(models.Model):
    """One group of a board: what links its 4 words, and how hard it is to see (1 to 4)."""

    puzzle = models.ForeignKey(GroupsPuzzle, on_delete=models.CASCADE, related_name="groups")
    level = models.PositiveSmallIntegerField(
        choices=[(level, str(level)) for level in rules.LEVELS],
        help_text="1 is the easiest group to see, 4 the hardest.",
    )
    title = models.CharField(max_length=100, help_text="What the 4 words have in common.")
    word_1 = models.CharField(max_length=30)
    word_2 = models.CharField(max_length=30)
    word_3 = models.CharField(max_length=30)
    word_4 = models.CharField(max_length=30)

    class Meta:
        ordering = ["level"]

    def __str__(self) -> str:
        return self.title

    def save(self, *args, **kwargs):
        for field in ("word_1", "word_2", "word_3", "word_4"):
            setattr(self, field, rules.normalize(getattr(self, field)))
        self.title = self.title.strip()
        super().save(*args, **kwargs)

    @property
    def words(self) -> list[str]:
        return [self.word_1, self.word_2, self.word_3, self.word_4]
