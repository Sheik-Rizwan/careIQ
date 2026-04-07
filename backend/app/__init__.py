"""CareIQ Django App Configuration."""
from django.apps import AppConfig


class CareIQAppConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "app"
    verbose_name = "CareIQ"
