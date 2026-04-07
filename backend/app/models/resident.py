"""Resident models -- core patient data with all sub-profiles."""
import uuid
from django.db import models
from django.contrib.postgres.fields import ArrayField


class ResidentStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    ARCHIVED = "archived", "Archived"
    DISCHARGED = "discharged", "Discharged"
    DECEASED = "deceased", "Deceased"


class GenderChoice(models.TextChoices):
    MALE = "male", "Male"
    FEMALE = "female", "Female"
    OTHER = "other", "Other"
    PREFER_NOT_TO_SAY = "prefer_not_to_say", "Prefer Not To Say"


class MealType(models.TextChoices):
    BREAKFAST = "breakfast", "Breakfast"
    LUNCH = "lunch", "Lunch"
    DINNER = "dinner", "Dinner"
    SNACK = "snack", "Snack"


class Resident(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tenant = models.ForeignKey(
        "app.Tenant", on_delete=models.CASCADE, related_name="residents"
    )
    care_home = models.ForeignKey(
        "app.CareHome", on_delete=models.CASCADE, related_name="residents"
    )
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    dob = models.DateField()
    gender = models.CharField(
        max_length=20, choices=GenderChoice.choices, default=GenderChoice.PREFER_NOT_TO_SAY
    )
    room_number = models.CharField(max_length=20, blank=True, default="")
    photo_url = models.URLField(blank=True, default="")
    status = models.CharField(
        max_length=20, choices=ResidentStatus.choices, default=ResidentStatus.ACTIVE
    )
    emergency_contact_name = models.CharField(max_length=200, blank=True, default="")
    emergency_contact_phone = models.CharField(max_length=30, blank=True, default="")
    admitted_at = models.DateTimeField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "app_resident"
        ordering = ["last_name", "first_name"]
        indexes = [
            models.Index(fields=["tenant", "care_home"]),
            models.Index(fields=["tenant", "status"]),
        ]

    def __str__(self) -> str:
        return f"{self.first_name} {self.last_name} (Room {self.room_number})"

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"


class ResidentMedical(models.Model):
    resident = models.OneToOneField(
        Resident, on_delete=models.CASCADE, primary_key=True, related_name="medical"
    )
    tenant = models.ForeignKey("app.Tenant", on_delete=models.CASCADE)
    conditions = models.JSONField(default=list, blank=True)
    medications = models.JSONField(default=list, blank=True)
    allergies = models.JSONField(default=list, blank=True)
    gp_name = models.CharField(max_length=200, blank=True, default="")
    gp_phone = models.CharField(max_length=30, blank=True, default="")
    care_instructions = models.TextField(blank=True, default="")
    # Encrypted versions of sensitive fields
    conditions_encrypted = models.BinaryField(null=True, blank=True)
    medications_encrypted = models.BinaryField(null=True, blank=True)
    allergies_encrypted = models.BinaryField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "app_residentmedical"

    def __str__(self) -> str:
        return f"Medical: {self.resident}"


class ResidentPreferences(models.Model):
    resident = models.OneToOneField(
        Resident, on_delete=models.CASCADE, primary_key=True, related_name="preferences"
    )
    tenant = models.ForeignKey("app.Tenant", on_delete=models.CASCADE)
    food_likes = ArrayField(models.CharField(max_length=100), default=list, blank=True)
    food_dislikes = ArrayField(models.CharField(max_length=100), default=list, blank=True)
    dietary_flags = ArrayField(models.CharField(max_length=50), default=list, blank=True)
    daily_routine = models.TextField(blank=True, default="")
    language_primary = models.CharField(max_length=50, blank=True, default="English")
    language_secondary = models.CharField(max_length=50, blank=True, default="")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "app_residentpreferences"

    def __str__(self) -> str:
        return f"Preferences: {self.resident}"


class ResidentMeals(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    resident = models.ForeignKey(
        Resident, on_delete=models.CASCADE, related_name="meals"
    )
    tenant = models.ForeignKey("app.Tenant", on_delete=models.CASCADE)
    meal_type = models.CharField(max_length=20, choices=MealType.choices)
    assigned_items = models.JSONField(default=list, blank=True)
    date = models.DateField()
    notes = models.TextField(blank=True, default="")
    assigned_by = models.ForeignKey(
        "app.User", on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "app_residentmeals"
        ordering = ["-date", "meal_type"]

    def __str__(self) -> str:
        return f"{self.meal_type} for {self.resident} on {self.date}"


class ResidentMedicationsSchedule(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    resident = models.ForeignKey(
        Resident, on_delete=models.CASCADE, related_name="medication_schedules"
    )
    tenant = models.ForeignKey("app.Tenant", on_delete=models.CASCADE)
    medication_name = models.CharField(max_length=200)
    dosage = models.CharField(max_length=100)
    frequency = models.CharField(max_length=100)
    time_of_day = ArrayField(
        models.CharField(max_length=20), default=list, blank=True
    )
    assigned_by = models.ForeignKey(
        "app.User", on_delete=models.SET_NULL, null=True, blank=True
    )
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "app_residentmedicationsschedule"
        ordering = ["medication_name"]

    def __str__(self) -> str:
        return f"{self.medication_name} ({self.dosage}) for {self.resident}"


class ResidentLifestyle(models.Model):
    resident = models.OneToOneField(
        Resident, on_delete=models.CASCADE, primary_key=True, related_name="lifestyle"
    )
    tenant = models.ForeignKey("app.Tenant", on_delete=models.CASCADE)
    hobbies = ArrayField(models.CharField(max_length=100), default=list, blank=True)
    personality_traits = ArrayField(
        models.CharField(max_length=100), default=list, blank=True
    )
    life_history = models.TextField(blank=True, default="")
    emotional_triggers = models.JSONField(default=dict, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "app_residentlifestyle"

    def __str__(self) -> str:
        return f"Lifestyle: {self.resident}"
