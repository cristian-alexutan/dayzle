from django.apps import AppConfig


class GamesGroupsConfig(AppConfig):
    name = "apps.games.groups"
    label = "games_groups"

    def ready(self) -> None:
        from apps.puzzles.registry import register_game

        from .models import GroupsPuzzle
        from .services import seed_puzzle

        register_game(key="groups", name="Grupuri", content_model=GroupsPuzzle, seed=seed_puzzle)
