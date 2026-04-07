"""
JWT Authentication middleware -- decodes token, extracts user context, checks blacklist.
"""
import logging
from datetime import datetime, timezone
from typing import Optional

import jwt
from fastapi import Request, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.config import get_settings
from app.middleware.redis_client import get_redis

logger = logging.getLogger("careiq.auth")
settings = get_settings()

security = HTTPBearer(auto_error=False)

_public_key_cache: Optional[str] = None
_private_key_cache: Optional[str] = None


def _load_public_key() -> str:
    global _public_key_cache
    if _public_key_cache is None:
        with open(settings.jwt_public_key_path, "r") as f:
            _public_key_cache = f.read()
    return _public_key_cache


def _load_private_key() -> str:
    global _private_key_cache
    if _private_key_cache is None:
        with open(settings.jwt_private_key_path, "r") as f:
            _private_key_cache = f.read()
    return _private_key_cache


def create_access_token(payload: dict) -> str:
    """Create a JWT access token with RS256 signing."""
    private_key = _load_private_key()
    now = datetime.now(timezone.utc)
    token_payload = {
        **payload,
        "iat": now,
        "exp": now.timestamp() + (settings.jwt_access_token_expire_minutes * 60),
        "type": "access",
    }
    return jwt.encode(token_payload, private_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(payload: dict) -> str:
    """Create a JWT refresh token with RS256 signing."""
    private_key = _load_private_key()
    now = datetime.now(timezone.utc)
    token_payload = {
        **payload,
        "iat": now,
        "exp": now.timestamp() + (settings.jwt_refresh_token_expire_days * 86400),
        "type": "refresh",
    }
    return jwt.encode(token_payload, private_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict:
    """Decode and verify a JWT token."""
    public_key = _load_public_key()
    try:
        payload = jwt.decode(
            token,
            public_key,
            algorithms=[settings.jwt_algorithm],
            options={"verify_exp": True},
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.InvalidTokenError as e:
        raise HTTPException(status_code=401, detail=f"Invalid token: {str(e)}")


async def is_token_blacklisted(token: str) -> bool:
    """Check if a token has been blacklisted in Redis."""
    redis = get_redis()
    result = redis.get(f"token_blacklist:{token}")
    return result is not None


def blacklist_token(token: str, expires_in_seconds: int = 900) -> None:
    """Add a token to the Redis blacklist."""
    redis = get_redis()
    redis.setex(f"token_blacklist:{token}", expires_in_seconds, "1")


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> dict:
    """FastAPI dependency: extract and validate current user from JWT."""
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication required")

    token = credentials.credentials

    if await is_token_blacklisted(token):
        raise HTTPException(status_code=401, detail="Token has been revoked")

    payload = decode_token(token)

    if payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Invalid token type")

    return {
        "user_id": payload["user_id"],
        "tenant_id": payload["tenant_id"],
        "care_home_id": payload.get("care_home_id"),
        "email": payload["email"],
        "role": payload["role"],
        "token": token,
    }


async def require_admin(current_user: dict = Depends(get_current_user)) -> dict:
    """FastAPI dependency: require care_home_admin or super_admin role."""
    if current_user["role"] not in ("care_home_admin", "super_admin"):
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user


async def require_caregiver(current_user: dict = Depends(get_current_user)) -> dict:
    """FastAPI dependency: require at least caregiver role (any authenticated user)."""
    return current_user


def require_same_tenant(entity_tenant_id: str, user_tenant_id: str) -> None:
    """Verify that an entity belongs to the user's tenant. Raises 403 if not."""
    if str(entity_tenant_id) != str(user_tenant_id):
        raise HTTPException(
            status_code=403,
            detail="Access denied: entity belongs to another tenant",
        )
