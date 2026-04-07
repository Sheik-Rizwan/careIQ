"""
Resident router -- full CRUD with role-based access.
Admin: full CRUD | Caregiver: read + notes only
"""
import logging
from typing import Optional
from datetime import date

from fastapi import APIRouter, HTTPException, Depends, Query, Request

from app.schemas.resident import (
    ResidentCreate, ResidentUpdate, ResidentResponse, ResidentListResponse,
    MedicalUpdate, MedicalResponse,
    PreferencesUpdate, PreferencesResponse,
    MealCreate, MealResponse,
    MedicationScheduleCreate, MedicationScheduleResponse,
    LifestyleUpdate, LifestyleResponse,
    NoteCreate, NoteResponse,
    ResidentDashboard,
)
from app.services.resident_service import (
    list_residents, get_resident, create_resident, update_resident,
    soft_delete_resident, update_medical, update_preferences,
    update_meals, update_medications, update_lifestyle,
    get_resident_notes, create_note, get_resident_dashboard,
)
from app.middleware.auth import get_current_user, require_admin, require_caregiver
from app.models.tracking import CaregiverActivity

logger = logging.getLogger("careiq.residents_router")

router = APIRouter(prefix="/residents")


def _resident_to_response(r) -> ResidentResponse:
    return ResidentResponse(
        id=str(r.id),
        tenant_id=str(r.tenant_id),
        care_home_id=str(r.care_home_id),
        first_name=r.first_name,
        last_name=r.last_name,
        full_name=r.full_name,
        dob=r.dob,
        gender=r.gender,
        room_number=r.room_number,
        photo_url=r.photo_url,
        status=r.status,
        emergency_contact_name=r.emergency_contact_name,
        emergency_contact_phone=r.emergency_contact_phone,
        admitted_at=r.admitted_at,
        created_at=r.created_at,
    )


def _note_to_response(n) -> NoteResponse:
    return NoteResponse(
        id=str(n.id),
        note_text=n.note_text,
        voice_transcript=n.voice_transcript,
        is_critical=n.is_critical,
        author_id=str(n.author_id) if n.author_id else None,
        author_name=n.author.full_name if n.author else None,
        created_at=n.created_at,
    )


@router.get("", response_model=ResidentListResponse)
async def list_residents_endpoint(
    search: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    room: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(require_caregiver),
):
    """List residents with search, filter, and pagination."""
    result = list_residents(
        tenant_id=current_user["tenant_id"],
        care_home_id=current_user.get("care_home_id"),
        search=search,
        status=status,
        room=room,
        page=page,
        page_size=page_size,
    )
    return ResidentListResponse(
        residents=[_resident_to_response(r) for r in result["residents"]],
        total=result["total"],
        page=result["page"],
        page_size=result["page_size"],
    )


@router.post("", response_model=ResidentResponse, status_code=201)
async def create_resident_endpoint(
    body: ResidentCreate,
    request: Request,
    admin: dict = Depends(require_admin),
):
    """Create a new resident (admin only)."""
    try:
        resident = create_resident(
            tenant_id=admin["tenant_id"],
            care_home_id=admin["care_home_id"],
            data=body.model_dump(),
            user_id=admin["user_id"],
            ip_address=request.client.host if request.client else None,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return _resident_to_response(resident)


@router.get("/{resident_id}", response_model=ResidentResponse)
async def get_resident_endpoint(
    resident_id: str,
    current_user: dict = Depends(require_caregiver),
):
    """Get resident by ID."""
    try:
        resident = get_resident(resident_id, current_user["tenant_id"])
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    # Log activity: resident viewed
    CaregiverActivity.objects.create(
        user_id=current_user["user_id"],
        tenant_id=current_user["tenant_id"],
        resident=resident,
        action_type="resident_viewed",
    )

    return _resident_to_response(resident)


@router.patch("/{resident_id}", response_model=ResidentResponse)
async def update_resident_endpoint(
    resident_id: str,
    body: ResidentUpdate,
    request: Request,
    admin: dict = Depends(require_admin),
):
    """Update resident core fields (admin only)."""
    try:
        resident = update_resident(
            resident_id=resident_id,
            tenant_id=admin["tenant_id"],
            data=body.model_dump(exclude_none=True),
            user_id=admin["user_id"],
            ip_address=request.client.host if request.client else None,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return _resident_to_response(resident)


@router.delete("/{resident_id}", response_model=ResidentResponse)
async def delete_resident_endpoint(
    resident_id: str,
    request: Request,
    admin: dict = Depends(require_admin),
):
    """Soft-delete a resident (admin only) -- sets status to archived."""
    try:
        resident = soft_delete_resident(
            resident_id=resident_id,
            tenant_id=admin["tenant_id"],
            user_id=admin["user_id"],
            ip_address=request.client.host if request.client else None,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return _resident_to_response(resident)


@router.get("/{resident_id}/dashboard", response_model=ResidentDashboard)
async def get_dashboard_endpoint(
    resident_id: str,
    current_user: dict = Depends(require_caregiver),
):
    """Get full dashboard data for a resident."""
    try:
        data = get_resident_dashboard(resident_id, current_user["tenant_id"])
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return ResidentDashboard(
        resident=_resident_to_response(data["resident"]),
        medical=MedicalResponse.model_validate(data["medical"]) if data["medical"] else None,
        preferences=PreferencesResponse.model_validate(data["preferences"]) if data["preferences"] else None,
        lifestyle=LifestyleResponse.model_validate(data["lifestyle"]) if data["lifestyle"] else None,
        recent_notes=[_note_to_response(n) for n in data["recent_notes"]],
        todays_meals=[
            MealResponse(
                id=str(m.id), meal_type=m.meal_type, assigned_items=m.assigned_items,
                date=m.date, notes=m.notes,
                assigned_by=str(m.assigned_by_id) if m.assigned_by_id else None,
                created_at=m.created_at,
            ) for m in data["todays_meals"]
        ],
        todays_medications=[
            MedicationScheduleResponse(
                id=str(m.id), medication_name=m.medication_name, dosage=m.dosage,
                frequency=m.frequency, time_of_day=m.time_of_day, active=m.active,
                assigned_by=str(m.assigned_by_id) if m.assigned_by_id else None,
                created_at=m.created_at,
            ) for m in data["todays_medications"]
        ],
    )


@router.put("/{resident_id}/medical", response_model=MedicalResponse)
async def update_medical_endpoint(
    resident_id: str, body: MedicalUpdate, admin: dict = Depends(require_admin),
):
    """Update resident medical profile (admin only)."""
    try:
        medical = update_medical(resident_id, admin["tenant_id"], body.model_dump(), admin["user_id"])
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return MedicalResponse.model_validate(medical)


@router.put("/{resident_id}/preferences", response_model=PreferencesResponse)
async def update_preferences_endpoint(
    resident_id: str, body: PreferencesUpdate, admin: dict = Depends(require_admin),
):
    """Update resident preferences (admin only)."""
    try:
        prefs = update_preferences(resident_id, admin["tenant_id"], body.model_dump(), admin["user_id"])
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return PreferencesResponse.model_validate(prefs)


@router.put("/{resident_id}/meals")
async def update_meals_endpoint(
    resident_id: str, body: list[MealCreate], admin: dict = Depends(require_admin),
):
    """Assign meals to a resident (admin only)."""
    try:
        meals = update_meals(
            resident_id, admin["tenant_id"],
            [m.model_dump() for m in body], admin["user_id"],
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return [
        MealResponse(
            id=str(m.id), meal_type=m.meal_type, assigned_items=m.assigned_items,
            date=m.date, notes=m.notes,
            assigned_by=str(m.assigned_by_id) if m.assigned_by_id else None,
            created_at=m.created_at,
        ) for m in meals
    ]


@router.put("/{resident_id}/medications")
async def update_medications_endpoint(
    resident_id: str, body: list[MedicationScheduleCreate],
    admin: dict = Depends(require_admin),
):
    """Update medication schedules (admin only)."""
    try:
        meds = update_medications(
            resident_id, admin["tenant_id"],
            [m.model_dump() for m in body], admin["user_id"],
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return [
        MedicationScheduleResponse(
            id=str(m.id), medication_name=m.medication_name, dosage=m.dosage,
            frequency=m.frequency, time_of_day=m.time_of_day, active=m.active,
            assigned_by=str(m.assigned_by_id) if m.assigned_by_id else None,
            created_at=m.created_at,
        ) for m in meds
    ]


@router.put("/{resident_id}/lifestyle", response_model=LifestyleResponse)
async def update_lifestyle_endpoint(
    resident_id: str, body: LifestyleUpdate, admin: dict = Depends(require_admin),
):
    """Update resident lifestyle profile (admin only)."""
    try:
        lifestyle = update_lifestyle(resident_id, admin["tenant_id"], body.model_dump(), admin["user_id"])
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return LifestyleResponse.model_validate(lifestyle)


@router.get("/{resident_id}/notes")
async def get_notes_endpoint(
    resident_id: str,
    limit: int = Query(50, ge=1, le=200),
    current_user: dict = Depends(require_caregiver),
):
    """Get notes for a resident."""
    notes = get_resident_notes(resident_id, current_user["tenant_id"], limit)
    return [_note_to_response(n) for n in notes]


@router.post("/{resident_id}/notes", response_model=NoteResponse, status_code=201)
async def create_note_endpoint(
    resident_id: str,
    body: NoteCreate,
    current_user: dict = Depends(require_caregiver),
):
    """Create a note (caregivers and admins)."""
    try:
        note = create_note(
            resident_id=resident_id,
            tenant_id=current_user["tenant_id"],
            user_id=current_user["user_id"],
            note_text=body.note_text,
            voice_transcript=body.voice_transcript,
            is_critical=body.is_critical,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return _note_to_response(note)
