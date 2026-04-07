"""AuditLog model -- immutable, INSERT-only audit trail."""
import uuid
from django.db import models


class AuditLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(
        "app.Tenant", on_delete=models.CASCADE, related_name="audit_logs"
    )
    user = models.ForeignKey(
        "app.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    action_type = models.CharField(max_length=100)
    entity_type = models.CharField(max_length=100, blank=True, default="")
    entity_id = models.CharField(max_length=100, blank=True, default="")
    before_json = models.JSONField(null=True, blank=True)
    after_json = models.JSONField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "app_auditlog"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Audit: {self.action_type} by {self.user} on {self.entity_type}:{self.entity_id}"

    def save(self, *args, **kwargs):
        """Only allow INSERT, not UPDATE."""
        if self.pk and AuditLog.objects.filter(pk=self.pk).exists():
            raise ValueError("AuditLogs are immutable. Updates are not allowed.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        """Prevent deletion."""
        raise ValueError("AuditLogs are immutable. Deletion is not allowed.")
