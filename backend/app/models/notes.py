"""ResidentNote model -- append-only notes from caregivers and admins."""
import uuid
from django.db import models


class ResidentNote(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    resident = models.ForeignKey(
        "app.Resident", on_delete=models.CASCADE, related_name="notes"
    )
    tenant = models.ForeignKey("app.Tenant", on_delete=models.CASCADE)
    author = models.ForeignKey(
        "app.User", on_delete=models.SET_NULL, null=True, related_name="authored_notes"
    )
    note_text = models.TextField()
    voice_transcript = models.TextField(blank=True, default="")
    is_critical = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "app_residentnote"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        critical = " [CRITICAL]" if self.is_critical else ""
        return f"Note{critical} on {self.resident} by {self.author}"

    def save(self, *args, **kwargs):
        """Override save to enforce append-only: only allow INSERT, not UPDATE."""
        if self.pk and ResidentNote.objects.filter(pk=self.pk).exists():
            raise ValueError("ResidentNotes are append-only. Updates are not allowed.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        """Override delete to prevent deletion at the application level."""
        raise ValueError("ResidentNotes are append-only. Deletion is not allowed.")
