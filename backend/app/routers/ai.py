"""
AI router -- chat endpoints for caregiver and admin chatbots.
"""
import json
import logging

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import Optional

from app.middleware.auth import get_current_user, require_admin, require_caregiver
from app.ai.rag import query_resident, stream_resident_query, index_resident
from app.services.resident_service import get_resident
from app.models.ai import AIQueryLog
from app.models.tracking import CaregiverActivity

logger = logging.getLogger("careiq.ai_router")

router = APIRouter()


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    conversation_history: list[dict] = []
    stream: bool = True


class ChatResponse(BaseModel):
    response: str
    sources: list[str]
    response_time_ms: int


class FeedbackRequest(BaseModel):
    feedback: str = Field(..., pattern="^(helpful|not_helpful)$")


class AdminChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    resident_id: Optional[str] = None
    query_type: str = "resident"  # "resident" or "operational"
    conversation_history: list[dict] = []
    stream: bool = True


@router.post("/residents/{resident_id}/ai/chat")
async def resident_chat(
    resident_id: str,
    body: ChatRequest,
    current_user: dict = Depends(require_caregiver),
):
    """Caregiver + Admin chatbot -- scoped to a single resident."""
    # Verify access
    try:
        get_resident(resident_id, current_user["tenant_id"])
    except ValueError:
        raise HTTPException(status_code=404, detail="Resident not found")

    # Log activity
    CaregiverActivity.objects.create(
        user_id=current_user["user_id"],
        tenant_id=current_user["tenant_id"],
        resident_id=resident_id,
        action_type="ai_query",
        action_detail={"query": body.message[:200]},
    )

    if body.stream:
        return StreamingResponse(
            stream_resident_query(
                question=body.message,
                resident_id=resident_id,
                tenant_id=current_user["tenant_id"],
                user_id=current_user["user_id"],
                conversation_history=body.conversation_history,
                is_admin=current_user["role"] in ("care_home_admin", "super_admin"),
            ),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )
    else:
        result = query_resident(
            question=body.message,
            resident_id=resident_id,
            tenant_id=current_user["tenant_id"],
            user_id=current_user["user_id"],
            conversation_history=body.conversation_history,
            is_admin=current_user["role"] in ("care_home_admin", "super_admin"),
        )
        return ChatResponse(**result)


@router.post("/ai/admin/chat")
async def admin_chat(
    body: AdminChatRequest,
    admin: dict = Depends(require_admin),
):
    """Admin chatbot -- broader scope: cross-resident + operational queries."""
    if body.query_type == "resident" and body.resident_id:
        # Mode A: Resident-specific RAG query
        try:
            get_resident(body.resident_id, admin["tenant_id"])
        except ValueError:
            raise HTTPException(status_code=404, detail="Resident not found")

        if body.stream:
            return StreamingResponse(
                stream_resident_query(
                    question=body.message,
                    resident_id=body.resident_id,
                    tenant_id=admin["tenant_id"],
                    user_id=admin["user_id"],
                    conversation_history=body.conversation_history,
                    is_admin=True,
                ),
                media_type="text/event-stream",
            )
        else:
            result = query_resident(
                question=body.message,
                resident_id=body.resident_id,
                tenant_id=admin["tenant_id"],
                user_id=admin["user_id"],
                conversation_history=body.conversation_history,
                is_admin=True,
            )
            return ChatResponse(**result)

    elif body.query_type == "operational":
        # Mode B: Operational query via structured DB query
        result = _handle_operational_query(
            body.message, admin["tenant_id"], admin["user_id"]
        )
        return ChatResponse(**result)

    else:
        raise HTTPException(
            status_code=400,
            detail="For resident queries, provide resident_id. For operational queries, set query_type='operational'.",
        )


@router.post("/residents/{resident_id}/ai/feedback")
async def submit_feedback(
    resident_id: str,
    body: FeedbackRequest,
    current_user: dict = Depends(require_caregiver),
):
    """Submit helpful/not_helpful feedback on the last AI response."""
    last_query = (
        AIQueryLog.objects
        .filter(
            tenant_id=current_user["tenant_id"],
            resident_id=resident_id,
            user_id=current_user["user_id"],
        )
        .order_by("-created_at")
        .first()
    )

    if not last_query:
        raise HTTPException(status_code=404, detail="No recent query found")

    last_query.feedback = body.feedback
    last_query.save(update_fields=["feedback"])

    return {"message": "Feedback recorded", "success": True}


@router.post("/residents/{resident_id}/ai/reindex")
async def reindex_resident_endpoint(
    resident_id: str,
    admin: dict = Depends(require_admin),
):
    """Admin: trigger re-indexing of resident data in Pinecone."""
    try:
        get_resident(resident_id, admin["tenant_id"])
    except ValueError:
        raise HTTPException(status_code=404, detail="Resident not found")

    count = index_resident(resident_id, admin["tenant_id"])
    return {"message": f"Re-indexed {count} chunks", "chunks": count}


# -- Operational Query Handler --

def _handle_operational_query(
    question: str, tenant_id: str, user_id: str
) -> dict:
    """Handle operational queries by querying the database directly."""
    import time
    from app.models.tracking import CaregiverActivity
    from app.models.user import User
    from app.models.audit import AuditLog
    from django.db.models import Count, Q
    from datetime import datetime, timedelta, timezone

    start_time = time.time()
    now = datetime.now(timezone.utc)
    today = now.date()

    # Simple keyword-based query routing
    question_lower = question.lower()

    # Build context from database
    context_parts = []

    if any(kw in question_lower for kw in ["caregiver", "staff", "who", "attend"]):
        # Query caregiver activities
        activities = CaregiverActivity.objects.filter(
            tenant_id=tenant_id,
            timestamp__date=today,
        ).select_related("user", "resident")[:100]

        if activities:
            for act in activities[:20]:
                user_name = act.user.full_name if act.user else "Unknown"
                resident_name = f" -> {act.resident.full_name}" if act.resident else ""
                context_parts.append(
                    f"{user_name}: {act.action_type}{resident_name} at {act.timestamp.strftime('%H:%M')}"
                )

    if any(kw in question_lower for kw in ["query", "ai", "usage"]):
        # AI usage stats
        ai_logs = AIQueryLog.objects.filter(
            tenant_id=tenant_id,
            created_at__date=today,
        ).select_related("user")

        total = ai_logs.count()
        by_user = ai_logs.values("user__first_name", "user__last_name").annotate(
            count=Count("id")
        )
        context_parts.append(f"Total AI queries today: {total}")
        for entry in by_user:
            name = f"{entry['user__first_name']} {entry['user__last_name']}"
            context_parts.append(f"  {name}: {entry['count']} queries")

    if any(kw in question_lower for kw in ["audit", "log", "event"]):
        logs = AuditLog.objects.filter(
            tenant_id=tenant_id,
        ).order_by("-created_at")[:10]
        for log in logs:
            context_parts.append(
                f"{log.action_type} on {log.entity_type}:{log.entity_id} at {log.created_at.strftime('%Y-%m-%d %H:%M')}"
            )

    context = "\n".join(context_parts) if context_parts else "No matching data found for this query."

    # Use GPT-4o to interpret the context
    from app.ai.rag import _call_gpt, ADMIN_SYSTEM_PROMPT

    messages = [
        {"role": "system", "content": ADMIN_SYSTEM_PROMPT},
        {"role": "system", "content": f"OPERATIONAL DATA:\n\n{context}"},
        {"role": "user", "content": question},
    ]

    response_text = _call_gpt(messages)
    response_time_ms = int((time.time() - start_time) * 1000)

    AIQueryLog.objects.create(
        tenant_id=tenant_id,
        user_id=user_id,
        query_text=question,
        response_text=response_text,
        retrieved_chunks=[{"type": "operational"}],
        response_time_ms=response_time_ms,
    )

    return {
        "response": response_text,
        "sources": ["operational_data"],
        "response_time_ms": response_time_ms,
    }
