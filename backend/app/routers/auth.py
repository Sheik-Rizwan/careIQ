"""
Authentication router -- all /auth/ endpoints.
"""
import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Request, Depends, Response

from app.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    LoginResponse,
    UserResponse,
    TokenRefreshRequest,
    TokenRefreshResponse,
    InviteRequest,
    AcceptInviteRequest,
    PasswordResetRequest,
    PasswordResetConfirm,
    MessageResponse,
)
from app.services.auth_service import (
    register_care_home,
    login_user,
    logout_user,
    refresh_access_token,
    invite_caregiver,
    accept_invite,
    verify_email,
)
from app.middleware.auth import get_current_user, require_admin
from app.config import get_settings

logger = logging.getLogger("careiq.auth_router")
settings = get_settings()

router = APIRouter(prefix="/auth")


def _get_client_ip(request: Request) -> Optional[str]:
    """Extract client IP from request, considering proxies."""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


def _user_to_response(user) -> UserResponse:
    """Convert a User model to UserResponse schema."""
    return UserResponse(
        id=str(user.id),
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        role=user.role,
        tenant_id=str(user.tenant_id),
        care_home_id=str(user.care_home_id) if user.care_home_id else None,
        is_active=user.is_active,
        last_login=user.last_login,
    )


@router.post("/register", response_model=LoginResponse)
async def register(body: RegisterRequest, request: Request, response: Response):
    """Register a new care home with admin account."""
    try:
        result = register_care_home(
            care_home_name=body.care_home_name,
            admin_first_name=body.admin_first_name,
            admin_last_name=body.admin_last_name,
            email=body.email,
            password=body.password,
            ip_address=_get_client_ip(request),
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Set refresh token as HttpOnly cookie
    response.set_cookie(
        key="refresh_token",
        value=result["refresh_token"],
        httponly=True,
        secure=settings.app_env != "development",
        samesite="lax",
        max_age=settings.jwt_refresh_token_expire_days * 86400,
        path="/api/v1/auth",
    )

    return LoginResponse(
        access_token=result["access_token"],
        refresh_token=result["refresh_token"],
        expires_in=settings.jwt_access_token_expire_minutes * 60,
        user=_user_to_response(result["user"]),
    )


@router.post("/login", response_model=LoginResponse)
async def login(body: LoginRequest, request: Request, response: Response):
    """Login with email and password."""
    try:
        result = login_user(
            email=body.email,
            password=body.password,
            ip_address=_get_client_ip(request),
            device_info=request.headers.get("User-Agent", ""),
        )
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))

    response.set_cookie(
        key="refresh_token",
        value=result["refresh_token"],
        httponly=True,
        secure=settings.app_env != "development",
        samesite="lax",
        max_age=settings.jwt_refresh_token_expire_days * 86400,
        path="/api/v1/auth",
    )

    return LoginResponse(
        access_token=result["access_token"],
        refresh_token=result["refresh_token"],
        expires_in=settings.jwt_access_token_expire_minutes * 60,
        user=_user_to_response(result["user"]),
    )


@router.post("/logout", response_model=MessageResponse)
async def logout(request: Request, current_user: dict = Depends(get_current_user)):
    """Logout: blacklist token and close session."""
    logout_user(
        user_id=current_user["user_id"],
        tenant_id=current_user["tenant_id"],
        token=current_user["token"],
        ip_address=_get_client_ip(request),
    )
    return MessageResponse(message="Logged out successfully")


@router.post("/refresh", response_model=TokenRefreshResponse)
async def refresh(body: TokenRefreshRequest):
    """Refresh an expired access token."""
    try:
        result = refresh_access_token(body.refresh_token)
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))

    return TokenRefreshResponse(
        access_token=result["access_token"],
        expires_in=settings.jwt_access_token_expire_minutes * 60,
    )


@router.post("/invite", response_model=MessageResponse)
async def invite(body: InviteRequest, admin: dict = Depends(require_admin)):
    """Admin invites a caregiver via email."""
    try:
        result = invite_caregiver(
            admin_user=admin,
            email=body.email,
            first_name=body.first_name,
            last_name=body.last_name,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return MessageResponse(message=result["message"])


@router.post("/accept-invite", response_model=LoginResponse)
async def accept_invitation(body: AcceptInviteRequest, response: Response):
    """Caregiver accepts invite and sets password."""
    try:
        result = accept_invite(
            invite_token=body.invite_token,
            first_name=body.first_name,
            last_name=body.last_name,
            password=body.password,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    response.set_cookie(
        key="refresh_token",
        value=result["refresh_token"],
        httponly=True,
        secure=settings.app_env != "development",
        samesite="lax",
        max_age=settings.jwt_refresh_token_expire_days * 86400,
        path="/api/v1/auth",
    )

    return LoginResponse(
        access_token=result["access_token"],
        refresh_token=result["refresh_token"],
        expires_in=settings.jwt_access_token_expire_minutes * 60,
        user=_user_to_response(result["user"]),
    )


@router.post("/verify-email/{token}", response_model=MessageResponse)
async def verify_email_endpoint(token: str):
    """Verify email address with token."""
    try:
        verify_email(token)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return MessageResponse(message="Email verified successfully")


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(body: PasswordResetRequest):
    """Request a password reset link."""
    from app.models.user import User
    from app.utils.email import send_password_reset_email
    import secrets

    try:
        user = User.objects.get(email=body.email)
        token = secrets.token_urlsafe(32)
        redis = __import__("app.middleware.redis_client", fromlist=["get_redis"]).get_redis()
        redis.setex(f"password_reset:{token}", 3600, str(user.id))  # 1 hour expiry
        send_password_reset_email(body.email, token)
    except User.DoesNotExist:
        pass  # Don't reveal whether email exists

    return MessageResponse(message="If the email exists, a reset link has been sent")


@router.post("/reset-password/confirm", response_model=MessageResponse)
async def confirm_password_reset(body: PasswordResetConfirm):
    """Confirm password reset with token and new password."""
    from app.models.user import User
    from app.services.auth_service import hash_password

    redis = __import__("app.middleware.redis_client", fromlist=["get_redis"]).get_redis()
    user_id = redis.get(f"password_reset:{body.token}")
    if not user_id:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")

    try:
        user = User.objects.get(id=user_id)
        user.password_hash = hash_password(body.new_password)
        user.failed_login_attempts = 0
        user.locked_until = None
        user.save(update_fields=["password_hash", "failed_login_attempts", "locked_until"])
        redis.delete(f"password_reset:{body.token}")
    except User.DoesNotExist:
        raise HTTPException(status_code=400, detail="User not found")

    return MessageResponse(message="Password reset successfully")
