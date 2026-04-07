"""
Resident care coverage scoring -- daily weighted score (0-100).
Alerts when residents haven't been attended to in > 8 hours.
"""
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional

from app.models.resident import Resident
from app.models.notes import ResidentNote
from app.models.tracking import CaregiverActivity
from app.models.resident import ResidentMeals, ResidentMedicationsSchedule

logger = logging.getLogger("careiq.ml.coverage")

# Weights for coverage scoring (must sum to 100)
WEIGHTS = {
    "attended": 30,       # Was the resident seen today?
    "notes_added": 25,    # Were notes added?
    "meals_assigned": 20, # Are meals assigned for today?
    "meds_tracked": 15,   # Are medications logged?
    "ai_checked": 10,     # Was AI consulted about this resident?
}


def calculate_coverage_scores(
    tenant_id: str,
    target_date: Optional[str] = None,
) -> list[dict]:
    """Calculate care coverage score for each active resident."""
    if target_date:
        date = datetime.strptime(target_date, "%Y-%m-%d").date()
    else:
        date = datetime.now(timezone.utc).date()

    residents = Resident.objects.filter(
        tenant_id=tenant_id, status="active"
    )

    scores = []
    now = datetime.now(timezone.utc)

    for resident in residents:
        # 1. Attended: was the resident viewed today?
        attended = CaregiverActivity.objects.filter(
            tenant_id=tenant_id,
            resident=resident,
            action_type="resident_viewed",
            timestamp__date=date,
        ).exists()

        # 2. Notes added today?
        notes_today = ResidentNote.objects.filter(
            tenant_id=tenant_id,
            resident=resident,
            created_at__date=date,
        ).count()

        # 3. Meals assigned for today?
        meals_assigned = ResidentMeals.objects.filter(
            tenant_id=tenant_id,
            resident=resident,
            date=date,
        ).count()

        # 4. Active medications tracked?
        meds_active = ResidentMedicationsSchedule.objects.filter(
            tenant_id=tenant_id,
            resident=resident,
            active=True,
        ).exists()

        # 5. AI consulted about this resident today?
        ai_checked = CaregiverActivity.objects.filter(
            tenant_id=tenant_id,
            resident=resident,
            action_type="ai_query",
            timestamp__date=date,
        ).exists()

        # Calculate score
        score = 0
        if attended:
            score += WEIGHTS["attended"]
        if notes_today > 0:
            score += WEIGHTS["notes_added"]
        if meals_assigned >= 3:  # breakfast + lunch + dinner
            score += WEIGHTS["meals_assigned"]
        elif meals_assigned > 0:
            score += WEIGHTS["meals_assigned"] * (meals_assigned / 3)
        if meds_active:
            score += WEIGHTS["meds_tracked"]
        if ai_checked:
            score += WEIGHTS["ai_checked"]

        # Last attended timestamp
        last_activity = CaregiverActivity.objects.filter(
            tenant_id=tenant_id,
            resident=resident,
        ).order_by("-timestamp").first()

        hours_since_last_activity = None
        alert = False
        if last_activity:
            delta = now - last_activity.timestamp
            hours_since_last_activity = round(delta.total_seconds() / 3600, 1)
            if hours_since_last_activity > 8:
                alert = True
        else:
            alert = True  # Never attended to

        scores.append({
            "resident_id": str(resident.id),
            "resident_name": resident.full_name,
            "room_number": resident.room_number,
            "score": round(score, 1),
            "grade": _score_to_grade(score),
            "details": {
                "attended": attended,
                "notes_today": notes_today,
                "meals_assigned": meals_assigned,
                "medications_tracked": meds_active,
                "ai_consulted": ai_checked,
            },
            "hours_since_last_activity": hours_since_last_activity,
            "alert": alert,
            "date": str(date),
        })

    return sorted(scores, key=lambda x: x["score"])


def _score_to_grade(score: float) -> str:
    """Convert numeric score to letter grade."""
    if score >= 90:
        return "A"
    elif score >= 75:
        return "B"
    elif score >= 60:
        return "C"
    elif score >= 40:
        return "D"
    return "F"
