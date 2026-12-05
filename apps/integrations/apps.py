from django.apps import AppConfig


class IntegrationsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.integrations"

    def ready(self):
        from apps.audit.services import subscribe

        from . import services as s

        subscribe("AccessClassChanged", s.on_access_class_changed)
