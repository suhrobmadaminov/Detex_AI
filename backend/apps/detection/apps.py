from django.apps import AppConfig


class DetectionConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.detection'
    label = 'detection'
    verbose_name = 'Detection'

    def ready(self) -> None:
        # Register system health checks for ML services, Redis, Elasticsearch
        import core.health  # noqa: F401
