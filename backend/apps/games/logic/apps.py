from django.apps import AppConfig


class GamesLogicConfig(AppConfig):
    name = "apps.games.logic"
    label = "games_logic"

    def ready(self) -> None:
        from apps.puzzles.registry import register_game

        from .models import LogicPuzzle
        from .services import seed_puzzle

        # Every day's grid is generated when the game is first opened, so admins don't schedule
        # them (see ``services.ensure_daily_puzzle``).
        register_game(
            key="logic",
            name="Sunspots",
            content_model=LogicPuzzle,
            seed=seed_puzzle,
            scheduled_by_admin=False,
        )
