"""Tenant model -- the top-level multi-tenancy entity."""
import uuid
from django.db import models


class TenantStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    SUSPENDED = "suspended", "Suspended"
    TRIAL = "trial", "Trial"


class TenantType(models.TextChoices):
    CARE_HOME = "care_home", "Care Home"
    HOSPITAL = "hospital", "Hospital"
    AGENCY = "agency", "Agency"


class Tenant(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    type = models.CharField(
        max_length=20, choices=TenantType.choices, default=TenantType.CARE_HOME
    )
    status = models.CharField(
        max_length=20, choices=TenantStatus.choices, default=TenantStatus.ACTIVE
    )
    storage_quota_gb = models.IntegerField(default=10)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "app_tenant"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.name
