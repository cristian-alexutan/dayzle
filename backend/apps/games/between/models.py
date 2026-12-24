"""Database models for the Between game app."""

from django.core.exceptions import ValidationError
from django.db import models

from apps.common.models import TimeStampedModel
from apps.puzzles.models import DailyPuzzle, Game

from . import rules


class DictionaryWord(models.Model):
    """One word of the whole dictionary, in any form: a valid guess, and possibly a secret.

    ``rank`` is its place in Romanian alphabetical order, so the distance between two words is
    the difference of their ranks. Filled only by ``manage.py import_dictionary``.
    """

    text = models.CharField(max_length=rules.MAX_WORD_LENGTH, unique=True)
    rank = models.PositiveIntegerField(db_index=True)
    is_lemma = models.BooleanField(
        "dictionary form", default=False, help_text="Singular, infinitive..., not an inflection."
    )
    is_answer = models.BooleanField(
        "possible secret", default=False, help_text="A common word that can be a day's secret."
    )

    class Meta:
        ordering = ["rank"]
        indexes = [
            models.Index(
                fields=["rank"], name="between_lemma_rank", condition=models.Q(is_lemma=True)
            ),
            models.Index(
                fields=["rank"], name="between_answer_rank", condition=models.Q(is_answer=True)
            ),
        ]

    def __str__(self) -> str:
        return self.text

    def clean(self) -> None:
        if not self.is_answer:
            return
        if not self.is_lemma:
            raise ValidationError({"is_answer": "A secret must be a dictionary form."})
        last_rank = DictionaryWord.objects.aggregate(last=models.Max("rank"))["last"] or 0
        if not rules.RANGE_SIDE <= self.rank <= last_rank - rules.RANGE_SIDE:
            raise ValidationError(
                {"is_answer": f"A secret needs {rules.RANGE_SIDE} words before and after it."}
            )


class BetweenPuzzle(TimeStampedModel):
    """The content of one day: its secret word. The two starting words come from its rank."""

    daily_puzzle = models.OneToOneField(
        DailyPuzzle,
        on_delete=models.CASCADE,
        related_name="between",
        limit_choices_to={"game": Game.BETWEEN},
    )
    answer = models.ForeignKey(
        DictionaryWord,
        on_delete=models.PROTECT,
        related_name="puzzles",
        limit_choices_to={"is_answer": True},
    )

    def __str__(self) -> str:
        return str(self.daily_puzzle)
