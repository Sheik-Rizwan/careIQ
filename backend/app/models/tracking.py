"""Caregiver tracking models -- sessions and activity logging."""
import uuid
from django.db import models


class CaregiverSession(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        "app.User", on_delete=models.CASCADE, related_name="sessions"
    )
    tenant = models.ForeignKey("app.Tenant", on_delete=models.CASCADE)
    care_home = models.ForeignKey(
        "app.CareHome", on_delete=models.CASCADE, related_name="sessions"
    )
    login_at = models.DateTimeField(auto_now_add=True)
    logout_at = models.DateTimeField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    device_info = models.TextField(blank=True, default="")
    session_token = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        db_table = "app_caregiversession"
        ordering = ["-login_at"]

    def __str__(self) -> str:
        status = "active" if self.logout_at is None else "ended"
        return f"Session ({status}): {self.user} at {self.login_at}"

    @property
    def is_active(self) -> bool:
        return self.logout_at is None


class CaregiverActivity(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        "app.User", on_delete=models.CASCADE, related_name="activities"
    )
    tenant = models.ForeignKey("app.Tenant", on_delete=models.CASCADE)
    resident = models.ForeignKey(
        "app.Resident",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="caregiver_activities",
    )
    action_type = models.CharField(max_length=50)
    action_detail = models.JSONField(default=dict, blank=True)
    duration_seconds = models.IntegerField(default=0)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "app_caregiveractivity"
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["tenant", "user", "timestamp"]),
            models.Index(fields=["tenant", "resident", "timestamp"]),
        ]

    def __str__(self) -> str:
        return f"{self.action_type}: {self.user} → {self.resident or 'N/A'}"
