"""
Resident service -- business logic for resident CRUD and sub-resource management.
"""
import logging
from datetime import date, datetime, timezone
from typing import Optional

from django.db.models import Q

from app.models.resident import (
    Resident,
    ResidentMedical,
    ResidentPreferences,
    ResidentMeals,
    ResidentMedicationsSchedule,
    ResidentLifestyle,
)
from app.models.notes import ResidentNote
from app.models.tracking import CaregiverActivity
from app.utils.audit import log_audit
from app.utils.encryption import encrypt_json, decrypt_json

logger = logging.getLogger("careiq.resident_service")


def list_residents(
    tenant_id: str,
    care_home_id: Optional[str] = None,
    search: Optional[str] = None,
    status: Optional[str] = None,
    room: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
) -> dict:
    """List residents with filtering and pagination."""
    qs = Resident.objects.filter(tenant_id=tenant_id)

    if care_home_id:
        qs = qs.filter(care_home_id=care_home_id)
    if status:
        qs = qs.filter(status=status)
    if room:
        qs = qs.filter(room_number__icontains=room)
    if search:
        qs = qs.filter(
            Q(first_name__icontains=search)
            | Q(last_name__icontains=search)
            | Q(room_number__icontains=search)
        )

    total = qs.count()
    offset = (page - 1) * page_size
    residents = list(qs[offset : offset + page_size])

    return {
        "residents": residents,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


def get_resident(resident_id: str, tenant_id: str) -> Resident:
    """Get a single resident by ID, ensuring tenant isolation."""
    try:
        return Resident.objects.get(id=resident_id, tenant_id=tenant_id)
    except Resident.DoesNotExist:
        raise ValueError("Resident not found")


def create_resident(
    tenant_id: str,
    care_home_id: str,
    data: dict,
    user_id: str,
    ip_address: Optional[str] = None,
) -> Resident:
    """Create a new resident with validation."""
    resident = Resident.objects.create(
        tenant_id=tenant_id,
        care_home_id=care_home_id,
        first_name=data["first_name"],
        last_name=data["last_name"],
        dob=data["dob"],
        gender=data.get("gender", "prefer_not_to_say"),
        room_number=data.get("room_number", ""),
        photo_url=data.get("photo_url", ""),
        emergency_contact_name=data.get("emergency_contact_name", ""),
        emergency_contact_phone=data.get("emergency_contact_phone", ""),
    )

    # Create empty sub-profiles
    ResidentMedical.objects.create(resident=resident, tenant_id=tenant_id)
    ResidentPreferences.objects.create(resident=resident, tenant_id=tenant_id)
    ResidentLifestyle.objects.create(resident=resident, tenant_id=tenant_id)

    log_audit(
        tenant_id=tenant_id,
        user_id=user_id,
        action_type="resident_created",
        entity_type="resident",
        entity_id=str(resident.id),
        after_json={"name": resident.full_name, "room": resident.room_number},
        ip_address=ip_address,
    )

    # Trigger async re-index
    _trigger_reindex(str(resident.id), tenant_id)

    return resident


def update_resident(
    resident_id: str,
    tenant_id: str,
    data: dict,
    user_id: str,
    ip_address: Optional[str] = None,
) -> Resident:
    """Update resident core fields."""
    resident = get_resident(resident_id, tenant_id)
    before = {
        "first_name": resident.first_name,
        "last_name": resident.last_name,
        "room_number": resident.room_number,
        "status": resident.status,
    }

    for field, value in data.items():
        if value is not None and hasattr(resident, field):
            setattr(resident, field, value)
    resident.save()

    after = {
        "first_name": resident.first_name,
        "last_name": resident.last_name,
        "room_number": resident.room_number,
        "status": resident.status,
    }

    log_audit(
        tenant_id=tenant_id,
        user_id=user_id,
        action_type="resident_updated",
        entity_type="resident",
        entity_id=str(resident.id),
        before_json=before,
        after_json=after,
        ip_address=ip_address,
    )

    _trigger_reindex(str(resident.id), tenant_id)
    return resident


def soft_delete_resident(
    resident_id: str, tenant_id: str, user_id: str, ip_address: Optional[str] = None
) -> Resident:
    """Soft-delete a resident by setting status to archived."""
    resident = get_resident(resident_id, tenant_id)
    before_status = resident.status
    resident.status = "archived"
    resident.save(update_fields=["status"])

    log_audit(
        tenant_id=tenant_id,
        user_id=user_id,
        action_type="resident_archived",
        entity_type="resident",
        entity_id=str(resident.id),
        before_json={"status": before_status},
        after_json={"status": "archived"},
        ip_address=ip_address,
    )
    return resident


def update_medical(
    resident_id: str, tenant_id: str, data: dict, user_id: str
) -> ResidentMedical:
    """Update medical profile with encryption for sensitive fields."""
    resident = get_resident(resident_id, tenant_id)
    medical, _ = ResidentMedical.objects.get_or_create(
        resident=resident, defaults={"tenant_id": tenant_id}
    )

    medical.conditions = data.get("conditions", medical.conditions)
    medical.medications = data.get("medications", medical.medications)
    medical.allergies = data.get("allergies", medical.allergies)
    medical.gp_name = data.get("gp_name", medical.gp_name)
    medical.gp_phone = data.get("gp_phone", medical.gp_phone)
    medical.care_instructions = data.get("care_instructions", medical.care_instructions)

    # Encrypt sensitive fields
    medical.conditions_encrypted = encrypt_json(medical.conditions, tenant_id)
    medical.medications_encrypted = encrypt_json(medical.medications, tenant_id)
    medical.allergies_encrypted = encrypt_json(medical.allergies, tenant_id)

    medical.save()

    log_audit(
        tenant_id=tenant_id,
        user_id=user_id,
        action_type="resident_medical_updated",
        entity_type="resident_medical",
        entity_id=str(resident_id),
    )

    _trigger_reindex(str(resident_id), tenant_id)
    return medical


def update_preferences(
    resident_id: str, tenant_id: str, data: dict, user_id: str
) -> ResidentPreferences:
    """Update resident preferences."""
    resident = get_resident(resident_id, tenant_id)
    prefs, _ = ResidentPreferences.objects.get_or_create(
        resident=resident, defaults={"tenant_id": tenant_id}
    )

    for field in ["food_likes", "food_dislikes", "dietary_flags", "daily_routine",
                  "language_primary", "language_secondary"]:
        if field in data:
            setattr(prefs, field, data[field])

    prefs.save()
    _trigger_reindex(str(resident_id), tenant_id)
    return prefs


def update_meals(
    resident_id: str, tenant_id: str, meals_data: list[dict], user_id: str
) -> list:
    """Assign meals to a resident for given dates."""
    resident = get_resident(resident_id, tenant_id)
    created_meals = []

    for meal_data in meals_data:
        meal = ResidentMeals.objects.create(
            resident=resident,
            tenant_id=tenant_id,
            meal_type=meal_data["meal_type"],
            assigned_items=meal_data.get("assigned_items", []),
            date=meal_data["date"],
            notes=meal_data.get("notes", ""),
            assigned_by_id=user_id,
        )
        created_meals.append(meal)

    _trigger_reindex(str(resident_id), tenant_id)
    return created_meals


def update_medications(
    resident_id: str, tenant_id: str, meds_data: list[dict], user_id: str
) -> list:
    """Create or update medication schedules for a resident."""
    resident = get_resident(resident_id, tenant_id)

    # Deactivate existing schedules and create new ones
    ResidentMedicationsSchedule.objects.filter(
        resident=resident, tenant_id=tenant_id
    ).update(active=False)

    created_meds = []
    for med in meds_data:
        schedule = ResidentMedicationsSchedule.objects.create(
            resident=resident,
            tenant_id=tenant_id,
            medication_name=med["medication_name"],
            dosage=med["dosage"],
            frequency=med.get("frequency", ""),
            time_of_day=med.get("time_of_day", []),
            assigned_by_id=user_id,
            active=med.get("active", True),
        )
        created_meds.append(schedule)

    _trigger_reindex(str(resident_id), tenant_id)
    return created_meds


def update_lifestyle(
    resident_id: str, tenant_id: str, data: dict, user_id: str
) -> ResidentLifestyle:
    """Update resident lifestyle profile."""
    resident = get_resident(resident_id, tenant_id)
    lifestyle, _ = ResidentLifestyle.objects.get_or_create(
        resident=resident, defaults={"tenant_id": tenant_id}
    )

    for field in ["hobbies", "personality_traits", "life_history", "emotional_triggers"]:
        if field in data:
            setattr(lifestyle, field, data[field])

    lifestyle.save()
    _trigger_reindex(str(resident_id), tenant_id)
    return lifestyle


def get_resident_notes(
    resident_id: str, tenant_id: str, limit: int = 50
) -> list:
    """Get notes for a resident, newest first."""
    return list(
        ResidentNote.objects.filter(
            resident_id=resident_id, tenant_id=tenant_id
        )
        .select_related("author")[:limit]
    )


def create_note(
    resident_id: str,
    tenant_id: str,
    user_id: str,
    note_text: str,
    voice_transcript: str = "",
    is_critical: bool = False,
) -> ResidentNote:
    """Create a new note (append-only)."""
    resident = get_resident(resident_id, tenant_id)

    note = ResidentNote(
        resident=resident,
        tenant_id=tenant_id,
        author_id=user_id,
        note_text=note_text,
        voice_transcript=voice_transcript,
        is_critical=is_critical,
    )
    note.save()

    # Log caregiver activity
    CaregiverActivity.objects.create(
        user_id=user_id,
        tenant_id=tenant_id,
        resident=resident,
        action_type="note_added",
        action_detail={
            "note_id": str(note.id),
            "is_critical": is_critical,
            "has_voice": bool(voice_transcript),
        },
    )

    log_audit(
        tenant_id=tenant_id,
        user_id=user_id,
        action_type="note_created",
        entity_type="resident_note",
        entity_id=str(note.id),
    )

    _trigger_reindex(str(resident_id), tenant_id)
    return note


def get_resident_dashboard(resident_id: str, tenant_id: str) -> dict:
    """Get full dashboard data for a resident."""
    resident = get_resident(resident_id, tenant_id)
    today = date.today()

    medical = ResidentMedical.objects.filter(resident=resident).first()
    preferences = ResidentPreferences.objects.filter(resident=resident).first()
    lifestyle = ResidentLifestyle.objects.filter(resident=resident).first()
    recent_notes = list(
        ResidentNote.objects.filter(resident=resident)
        .select_related("author")[:5]
    )
    todays_meals = list(
        ResidentMeals.objects.filter(resident=resident, date=today)
    )
    todays_meds = list(
        ResidentMedicationsSchedule.objects.filter(resident=resident, active=True)
    )

    return {
        "resident": resident,
        "medical": medical,
        "preferences": preferences,
        "lifestyle": lifestyle,
        "recent_notes": recent_notes,
        "todays_meals": todays_meals,
        "todays_medications": todays_meds,
    }


def _trigger_reindex(resident_id: str, tenant_id: str) -> None:
    """Trigger async Celery task to re-index resident data in Pinecone."""
    try:
        from app.tasks.indexing import reindex_resident
        reindex_resident.delay(resident_id, tenant_id)
    except Exception as e:
        logger.warning(f"Failed to trigger reindex for resident {resident_id}: {e}")
