"""
Audit logging utility -- creates immutable AuditLog entries.
"""
import logging
from typing import Optional

from app.models.audit import AuditLog

logger = logging.getLogger("careiq.audit")


def log_audit(
    tenant_id: str,
    user_id: Optional[str],
    action_type: str,
    entity_type: str = "",
    entity_id: str = "",
    before_json: Optional[dict] = None,
    after_json: Optional[dict] = None,
    ip_address: Optional[str] = None,
) -> AuditLog:
    """Create an immutable audit log entry. Never logs PII in plain text."""
    entry = AuditLog(
        tenant_id=tenant_id,
        user_id=user_id,
        action_type=action_type,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id else "",
        before_json=_sanitize_pii(before_json),
        after_json=_sanitize_pii(after_json),
        ip_address=ip_address,
    )
    entry.save()
    logger.info(
        f"Audit: {action_type} on {entity_type}:{entity_id} by user {user_id}"
    )
    return entry


def _sanitize_pii(data: Optional[dict]) -> Optional[dict]:
    """Remove or mask PII fields from audit log data. Never store raw PII."""
    if data is None:
        return None

    sensitive_fields = {
        "password", "password_hash", "ssn", "social_security",
        "credit_card", "bank_account", "session_token",
    }
    sanitized = {}
    for key, value in data.items():
        if key.lower() in sensitive_fields:
            sanitized[key] = "***REDACTED***"
        elif isinstance(value, dict):
            sanitized[key] = _sanitize_pii(value)
        else:
            sanitized[key] = value
    return sanitized
