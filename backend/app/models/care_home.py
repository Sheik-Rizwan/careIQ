"""CareHome model -- a physical care home facility belonging to a tenant."""
import uuid
from django.db import models


class CareHome(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(
        "app.Tenant", on_delete=models.CASCADE, related_name="care_homes"
    )
    name = models.CharField(max_length=255)
    address = models.TextField(blank=True, default="")
    logo_url = models.URLField(blank=True, default="")
    timezone = models.CharField(max_length=50, default="UTC")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "app_carehome"
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.tenant.name})"
