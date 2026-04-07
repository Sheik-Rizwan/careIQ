"""
Tracking router -- caregiver activity tracking and real-time status.
"""
import csv
import io
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import StreamingResponse

from app.middleware.auth import require_admin
from app.middleware.redis_client import get_redis
from app.models.tracking import CaregiverSession, CaregiverActivity
from app.models.user import User

logger = logging.getLogger("careiq.tracking_router")

router = APIRouter(prefix="/tracking")


@router.get("/live")
async def get_live_tracking(admin: dict = Depends(require_admin)):
    """Get currently online caregivers (real-time from Redis)."""
    redis = get_redis()
    tenant_id = admin["tenant_id"]

    # Get active sessions from Redis
    active = redis.hgetall(f"active_sessions:{tenant_id}")

    online_caregivers = []
    for user_id, session_data in active.items():
        parts = session_data.split(":", 2)
        care_home_id = parts[0] if len(parts) > 0 else ""
        ip = parts[1] if len(parts) > 1 else ""
        login_time = parts[2] if len(parts) > 2 else ""

        try:
            user = User.objects.get(id=user_id, tenant_id=tenant_id)
        except User.DoesNotExist:
            continue

        # Get today's stats
        today = datetime.now(timezone.utc).date()
        today_activities = CaregiverActivity.objects.filter(
            user_id=user_id, tenant_id=tenant_id, timestamp__date=today
        )
        residents_served = today_activities.values("resident_id").distinct().count()
        notes_count = today_activities.filter(action_type="note_added").count()
        ai_queries = today_activities.filter(action_type="ai_query").count()

        # Current resident being viewed (latest activity)
        latest = today_activities.filter(
            action_type="resident_viewed"
        ).select_related("resident").first()

        online_caregivers.append({
            "user_id": str(user.id),
            "name": user.full_name,
            "email": user.email,
            "role": user.role,
            "login_time": login_time,
            "ip_address": ip,
            "current_resident": {
                "id": str(latest.resident_id),
                "name": latest.resident.full_name,
            } if latest and latest.resident else None,
            "today_stats": {
                "residents_served": residents_served,
                "notes_added": notes_count,
                "ai_queries": ai_queries,
            },
        })

    return {
        "online_count": len(online_caregivers),
        "caregivers": online_caregivers,
    }


@router.get("/caregiver/{caregiver_id}")
async def get_caregiver_tracking(
    caregiver_id: str,
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    admin: dict = Depends(require_admin),
):
    """Get full activity history for a specific caregiver."""
    # Verify caregiver belongs to same tenant
    try:
        caregiver = User.objects.get(id=caregiver_id, tenant_id=admin["tenant_id"])
    except User.DoesNotExist:
        raise HTTPException(status_code=404, detail="Caregiver not found")

    # Build query
    qs = CaregiverActivity.objects.filter(
        user_id=caregiver_id, tenant_id=admin["tenant_id"]
    ).select_related("resident")

    if date_from:
        qs = qs.filter(timestamp__date__gte=date_from)
    if date_to:
        qs = qs.filter(timestamp__date__lte=date_to)

    total = qs.count()
    offset = (page - 1) * page_size
    activities = list(qs[offset : offset + page_size])

    # Sessions
    sessions_qs = CaregiverSession.objects.filter(
        user_id=caregiver_id, tenant_id=admin["tenant_id"]
    )
    if date_from:
        sessions_qs = sessions_qs.filter(login_at__date__gte=date_from)
    if date_to:
        sessions_qs = sessions_qs.filter(login_at__date__lte=date_to)

    sessions = [
        {
            "id": str(s.id),
            "login_at": s.login_at.isoformat(),
            "logout_at": s.logout_at.isoformat() if s.logout_at else None,
            "duration_minutes": (
                (s.logout_at - s.login_at).total_seconds() / 60
                if s.logout_at else None
            ),
            "ip_address": s.ip_address,
        }
        for s in sessions_qs[:50]
    ]

    return {
        "caregiver": {
            "id": str(caregiver.id),
            "name": caregiver.full_name,
            "email": caregiver.email,
            "role": caregiver.role,
            "is_active": caregiver.is_active,
            "last_login": caregiver.last_login.isoformat() if caregiver.last_login else None,
        },
        "sessions": sessions,
        "activities": [
            {
                "id": str(a.id),
                "action_type": a.action_type,
                "action_detail": a.action_detail,
                "resident_name": a.resident.full_name if a.resident else None,
                "resident_id": str(a.resident_id) if a.resident_id else None,
                "duration_seconds": a.duration_seconds,
                "timestamp": a.timestamp.isoformat(),
            }
            for a in activities
        ],
        "total_activities": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/report")
async def get_tracking_report(
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    format: str = Query("json"),
    admin: dict = Depends(require_admin),
):
    """Generate caregiver activity report (JSON or CSV)."""
    tenant_id = admin["tenant_id"]

    qs = CaregiverActivity.objects.filter(
        tenant_id=tenant_id
    ).select_related("user", "resident")

    if date_from:
        qs = qs.filter(timestamp__date__gte=date_from)
    if date_to:
        qs = qs.filter(timestamp__date__lte=date_to)

    activities = list(qs[:5000])

    if format == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "Timestamp", "Caregiver", "Email", "Action",
            "Resident", "Duration (s)", "Details",
        ])
        for a in activities:
            writer.writerow([
                a.timestamp.isoformat(),
                a.user.full_name if a.user else "Unknown",
                a.user.email if a.user else "",
                a.action_type,
                a.resident.full_name if a.resident else "",
                a.duration_seconds,
                str(a.action_detail),
            ])

        output.seek(0)
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=caregiver_report.csv"},
        )

    return {
        "total": len(activities),
        "report": [
            {
                "timestamp": a.timestamp.isoformat(),
                "caregiver": a.user.full_name if a.user else "Unknown",
                "action": a.action_type,
                "resident": a.resident.full_name if a.resident else None,
                "duration_seconds": a.duration_seconds,
            }
            for a in activities
        ],
    }
