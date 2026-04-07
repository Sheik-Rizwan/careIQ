"""
Celery application configuration with beat schedule.
"""
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "app.django_settings")

import django
django.setup()

from celery import Celery
from celery.schedules import crontab

from app.config import get_settings

settings = get_settings()

celery_app = Celery(
    "careiq",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,  # 1 hour max per task
    worker_prefetch_multiplier=1,
)

# ── Beat Schedule (Celery Beat -- scheduled tasks) ────────
celery_app.conf.beat_schedule = {
    # Database backup every 6 hours
    "database-backup-every-6h": {
        "task": "app.tasks.backup.run_all_tenant_backups",
        "schedule": crontab(minute=0, hour="*/6"),
    },
    # ML anomaly detection daily at midnight
    "anomaly-detection-daily": {
        "task": "app.tasks.ml.run_anomaly_detection",
        "schedule": crontab(minute=0, hour=0),
    },
    # Coverage scoring daily at 6am
    "coverage-scoring-daily": {
        "task": "app.tasks.ml.run_coverage_scoring",
        "schedule": crontab(minute=0, hour=6),
    },
}

# Auto-discover tasks in the tasks package
celery_app.autodiscover_tasks(["app.tasks"])
