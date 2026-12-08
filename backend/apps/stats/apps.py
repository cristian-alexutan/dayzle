from django.apps import AppConfig


class StatsConfig(AppConfig):
    name = "apps.stats"
    label = "stats"

    def ready(self) -> None:
        from apps.results.signals import game_finished

        from .services import on_game_finished

        # Streaks follow every finished game; results never imports stats.
        game_finished.connect(on_game_finished, dispatch_uid="stats.streaks")
