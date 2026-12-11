from django.apps import AppConfig
from django.db.models.signals import post_migrate


class StatsConfig(AppConfig):
    name = "apps.stats"
    label = "stats"

    def ready(self) -> None:
        from . import receivers  # noqa: F401
        from .services import sync_definitions

        post_migrate.connect(sync_definitions, sender=self)
