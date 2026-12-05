from django.apps import AppConfig


class NotificationsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.notifications"

    def ready(self):
        from apps.audit.services import subscribe

        from . import services as s

        subscribe("AssetRegistered", s.on_asset_registered)
        subscribe("MetadataValidated", s.on_metadata_validated)
        subscribe("AccessRequested", s.on_access_requested)
        subscribe("AccessDecided", s.on_access_decided)
