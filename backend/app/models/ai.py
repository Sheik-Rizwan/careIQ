"""AIQueryLog model -- logs every AI chat query and response."""
import uuid
from django.db import models


class AIQueryLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey("app.Tenant", on_delete=models.CASCADE)
    resident = models.ForeignKey(
        "app.Resident",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ai_query_logs",
    )
    user = models.ForeignKey(
        "app.User",
        on_delete=models.SET_NULL,
        null=True,
        related_name="ai_query_logs",
    )
    query_text = models.TextField()
    response_text = models.TextField(blank=True, default="")
    retrieved_chunks = models.JSONField(default=list, blank=True)
    response_time_ms = models.IntegerField(default=0)
    feedback = models.CharField(max_length=10, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "app_aiquerylog"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"AI Query by {self.user}: {self.query_text[:80]}..."
