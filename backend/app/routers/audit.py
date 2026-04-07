"""
Audit router -- filterable audit log viewer (admin only, read-only).
"""
import logging
from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.middleware.auth import require_admin
from app.models.audit import AuditLog

logger = logging.getLogger("careiq.audit_router")

router = APIRouter(prefix="/audit")


@router.get("")
async def list_audit_logs(
    user_id: Optional[str] = Query(None),
    action_type: Optional[str] = Query(None),
    entity_type: Optional[str] = Query(None),
    entity_id: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    admin: dict = Depends(require_admin),
):
    """List audit logs with filtering (admin only). Immutable -- no edit/delete."""
    qs = AuditLog.objects.filter(tenant_id=admin["tenant_id"]).select_related("user")

    if user_id:
        qs = qs.filter(user_id=user_id)
    if action_type:
        qs = qs.filter(action_type__icontains=action_type)
    if entity_type:
        qs = qs.filter(entity_type__icontains=entity_type)
    if entity_id:
        qs = qs.filter(entity_id=entity_id)
    if date_from:
        qs = qs.filter(created_at__date__gte=date_from)
    if date_to:
        qs = qs.filter(created_at__date__lte=date_to)

    total = qs.count()
    offset = (page - 1) * page_size
    logs = list(qs[offset : offset + page_size])

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "logs": [
            {
                "id": str(log.id),
                "user_id": str(log.user_id) if log.user_id else None,
                "user_name": log.user.full_name if log.user else None,
                "action_type": log.action_type,
                "entity_type": log.entity_type,
                "entity_id": log.entity_id,
                "before_json": log.before_json,
                "after_json": log.after_json,
                "ip_address": log.ip_address,
                "created_at": log.created_at.isoformat(),
            }
            for log in logs
        ],
    }
