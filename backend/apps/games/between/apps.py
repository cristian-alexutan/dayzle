from django.apps import AppConfig


class GamesBetweenConfig(AppConfig):
    name = "apps.games.between"
    label = "games_between"

    def ready(self) -> None:
        from apps.puzzles.registry import register_game

        from .models import BetweenPuzzle
        from .services import seed_puzzle

        register_game(
            key="between", name="Printre cuvinte", content_model=BetweenPuzzle, seed=seed_puzzle
        )
