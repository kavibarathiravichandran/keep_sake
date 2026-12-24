from django.apps import AppConfig


class ScrapbookConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'scrapbook'

    def ready(self):
        import scrapbook.signals  # noqa: F401
