"""
CareIQ Django Settings -- used by Django ORM inside FastAPI.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("POSTGRES_DB", "careiq"),
        "USER": os.getenv("POSTGRES_USER", "careiq_user"),
        "PASSWORD": os.getenv("POSTGRES_PASSWORD", "careiq_dev_password_change_me"),
        "HOST": os.getenv("POSTGRES_HOST", "localhost"),
        "PORT": os.getenv("POSTGRES_PORT", "5432"),
        "OPTIONS": {
            "options": "-c search_path=public",
        },
    }
}

INSTALLED_APPS = [
    "app",
]

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

USE_TZ = True
TIME_ZONE = "UTC"

SECRET_KEY = os.getenv("APP_SECRET_KEY", "django-insecure-dev-key-change-me")
