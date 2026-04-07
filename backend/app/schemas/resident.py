"""Resident schemas -- Pydantic v2 request/response models for all resident sub-resources."""
from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, Field


# ── Resident Core ────────────────────────────────────────
class ResidentCreate(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    dob: date
    gender: str = "prefer_not_to_say"
    room_number: str = ""
    photo_url: str = ""
    emergency_contact_name: str = ""
    emergency_contact_phone: str = ""


class ResidentUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    dob: Optional[date] = None
    gender: Optional[str] = None
    room_number: Optional[str] = None
    photo_url: Optional[str] = None
    status: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None


class ResidentResponse(BaseModel):
    id: str
    tenant_id: str
    care_home_id: str
    first_name: str
    last_name: str
    full_name: str
    dob: date
    gender: str
    room_number: str
    photo_url: str
    status: str
    emergency_contact_name: str
    emergency_contact_phone: str
    admitted_at: datetime
    created_at: datetime

    class Config:
        from_attributes = True


class ResidentListResponse(BaseModel):
    residents: list[ResidentResponse]
    total: int
    page: int
    page_size: int


# ── Medical ──────────────────────────────────────────────
class MedicalUpdate(BaseModel):
    conditions: list[str] = []
    medications: list[dict] = []
    allergies: list[dict] = []
    gp_name: str = ""
    gp_phone: str = ""
    care_instructions: str = ""


class MedicalResponse(BaseModel):
    conditions: list
    medications: list
    allergies: list
    gp_name: str
    gp_phone: str
    care_instructions: str
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ── Preferences ──────────────────────────────────────────
class PreferencesUpdate(BaseModel):
    food_likes: list[str] = []
    food_dislikes: list[str] = []
    dietary_flags: list[str] = []
    daily_routine: str = ""
    language_primary: str = "English"
    language_secondary: str = ""


class PreferencesResponse(BaseModel):
    food_likes: list[str]
    food_dislikes: list[str]
    dietary_flags: list[str]
    daily_routine: str
    language_primary: str
    language_secondary: str
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ── Meals ────────────────────────────────────────────────
class MealCreate(BaseModel):
    meal_type: str
    assigned_items: list[dict] = []
    date: date
    notes: str = ""


class MealResponse(BaseModel):
    id: str
    meal_type: str
    assigned_items: list
    date: date
    notes: str
    assigned_by: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ── Medications Schedule ─────────────────────────────────
class MedicationScheduleCreate(BaseModel):
    medication_name: str
    dosage: str
    frequency: str
    time_of_day: list[str] = []
    active: bool = True


class MedicationScheduleResponse(BaseModel):
    id: str
    medication_name: str
    dosage: str
    frequency: str
    time_of_day: list[str]
    active: bool
    assigned_by: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ── Lifestyle ────────────────────────────────────────────
class LifestyleUpdate(BaseModel):
    hobbies: list[str] = []
    personality_traits: list[str] = []
    life_history: str = ""
    emotional_triggers: dict = {}


class LifestyleResponse(BaseModel):
    hobbies: list[str]
    personality_traits: list[str]
    life_history: str
    emotional_triggers: dict
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ── Notes ────────────────────────────────────────────────
class NoteCreate(BaseModel):
    note_text: str = Field(..., min_length=1)
    voice_transcript: str = ""
    is_critical: bool = False


class NoteResponse(BaseModel):
    id: str
    note_text: str
    voice_transcript: str
    is_critical: bool
    author_id: Optional[str] = None
    author_name: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ── Dashboard ────────────────────────────────────────────
class ResidentDashboard(BaseModel):
    resident: ResidentResponse
    medical: Optional[MedicalResponse] = None
    preferences: Optional[PreferencesResponse] = None
    lifestyle: Optional[LifestyleResponse] = None
    recent_notes: list[NoteResponse] = []
    todays_meals: list[MealResponse] = []
    todays_medications: list[MedicationScheduleResponse] = []
