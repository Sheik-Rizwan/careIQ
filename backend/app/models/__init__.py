"""
CareIQ Models Package -- all Django ORM models.
"""
from app.models.tenant import Tenant
from app.models.care_home import CareHome
from app.models.user import User, UserRole
from app.models.resident import (
    Resident,
    ResidentStatus,
    ResidentMedical,
    ResidentPreferences,
    ResidentMeals,
    MealType,
    ResidentMedicationsSchedule,
    ResidentLifestyle,
)
from app.models.notes import ResidentNote
from app.models.tracking import CaregiverSession, CaregiverActivity
from app.models.audit import AuditLog
from app.models.ai import AIQueryLog
from app.models.backup import Backup

__all__ = [
    "Tenant",
    "CareHome",
    "User",
    "UserRole",
    "Resident",
    "ResidentStatus",
    "ResidentMedical",
    "ResidentPreferences",
    "ResidentMeals",
    "MealType",
    "ResidentMedicationsSchedule",
    "ResidentLifestyle",
    "ResidentNote",
    "CaregiverSession",
    "CaregiverActivity",
    "AuditLog",
    "AIQueryLog",
    "Backup",
]
