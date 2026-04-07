"""Backup model -- tracks database and snapshot backups."""
import uuid
from django.db import models


class BackupType(models.TextChoices):
    DATABASE = "database", "Database Backup"
    SQLITE = "sqlite", "SQLite Local Backup"
    SNAPSHOT = "snapshot", "Resident Snapshot"


class BackupStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    IN_PROGRESS = "in_progress", "In Progress"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"


class Backup(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(
        "app.Tenant", on_delete=models.CASCADE, related_name="backups"
    )
    backup_type = models.CharField(max_length=20, choices=BackupType.choices)
    file_path = models.CharField(max_length=500, blank=True, default="")
    s3_key = models.CharField(max_length=500, blank=True, default="")
    size_bytes = models.BigIntegerField(default=0)
    status = models.CharField(
        max_length=20, choices=BackupStatus.choices, default=BackupStatus.PENDING
    )
    error_message = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "app_backup"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.backup_type} backup for {self.tenant} ({self.status})"
