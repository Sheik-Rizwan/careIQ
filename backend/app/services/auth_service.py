"""
Authentication service -- business logic for signup, login, invite, and session management.
"""
import logging
import secrets
from datetime import datetime, timezone, timedelta
from typing import Optional

import bcrypt

from app.config import get_settings
from app.models.tenant import Tenant
from app.models.care_home import CareHome
from app.models.user import User, UserRole
from app.models.tracking import CaregiverSession
from app.middleware.auth import (
    create_access_token,
    create_refresh_token,
    decode_token,
    blacklist_token,
)
from app.middleware.redis_client import get_redis
from app.utils.audit import log_audit
from app.utils.email import send_verification_email, send_invite_email

logger = logging.getLogger("careiq.auth_service")
settings = get_settings()


def hash_password(password: str) -> str:
    """Hash a password using bcrypt with 12 rounds."""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=12)).decode()


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a password against its bcrypt hash."""
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def register_care_home(
    care_home_name: str,
    admin_first_name: str,
    admin_last_name: str,
    email: str,
    password: str,
    ip_address: Optional[str] = None,
) -> dict:
    """Register a new care home: creates tenant, care_home, and admin user."""
    # Check if email already exists
    if User.objects.filter(email=email).exists():
        raise ValueError("An account with this email already exists")

    # Step 1: Create tenant
    tenant = Tenant.objects.create(name=care_home_name)

    # Step 2: Create care home
    care_home = CareHome.objects.create(
        tenant=tenant,
        name=care_home_name,
    )

    # Step 3: Create admin user
    verification_token = secrets.token_urlsafe(32)
    user = User.objects.create(
        tenant=tenant,
        care_home=care_home,
        email=email,
        password_hash=hash_password(password),
        first_name=admin_first_name,
        last_name=admin_last_name,
        role=UserRole.CARE_HOME_ADMIN,
        email_verification_token=verification_token,
    )

    # Step 4: Send verification email
    send_verification_email(email, verification_token)

    # Step 5: Generate tokens
    token_payload = _build_token_payload(user)
    access_token = create_access_token(token_payload)
    refresh_token = create_refresh_token(token_payload)

    # Step 6: Create session
    _create_session(user, care_home, access_token, ip_address)

    # Step 7: Audit log
    log_audit(
        tenant_id=str(tenant.id),
        user_id=str(user.id),
        action_type="user_registered",
        entity_type="user",
        entity_id=str(user.id),
        after_json={"email": email, "role": user.role, "care_home": care_home_name},
        ip_address=ip_address,
    )

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "user": user,
    }


def login_user(email: str, password: str, ip_address: Optional[str] = None, device_info: str = "") -> dict:
    """Authenticate a user and create a new session."""
    try:
        user = User.objects.select_related("tenant", "care_home").get(email=email)
    except User.DoesNotExist:
        raise ValueError("Invalid email or password")

    # Check account lockout
    if user.locked_until and user.locked_until > datetime.now(timezone.utc):
        remaining = (user.locked_until - datetime.now(timezone.utc)).seconds
        raise ValueError(f"Account locked. Try again in {remaining} seconds.")

    # Verify password
    if not verify_password(password, user.password_hash):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= 5:
            user.locked_until = datetime.now(timezone.utc) + timedelta(minutes=15)
            user.save(update_fields=["failed_login_attempts", "locked_until"])
            raise ValueError("Account locked after 5 failed attempts. Try again in 15 minutes.")
        user.save(update_fields=["failed_login_attempts"])
        raise ValueError("Invalid email or password")

    if not user.is_active:
        raise ValueError("Account is deactivated. Contact your administrator.")

    # Reset failed attempts on successful login
    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login = datetime.now(timezone.utc)
    user.save(update_fields=["failed_login_attempts", "locked_until", "last_login"])

    # Generate tokens
    token_payload = _build_token_payload(user)
    access_token = create_access_token(token_payload)
    refresh_token = create_refresh_token(token_payload)

    # Create session
    care_home = user.care_home
    _create_session(user, care_home, access_token, ip_address, device_info)

    # Store active session in Redis for real-time tracking
    redis = get_redis()
    redis.hset(
        f"active_sessions:{str(user.tenant_id)}",
        str(user.id),
        f"{str(user.care_home_id)}:{ip_address}:{datetime.now(timezone.utc).isoformat()}",
    )

    # Audit log
    log_audit(
        tenant_id=str(user.tenant_id),
        user_id=str(user.id),
        action_type="user_login",
        entity_type="user",
        entity_id=str(user.id),
        ip_address=ip_address,
    )

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "user": user,
    }


def logout_user(user_id: str, tenant_id: str, token: str, ip_address: Optional[str] = None) -> None:
    """Logout: blacklist token, close session, remove from Redis."""
    # Blacklist the access token
    blacklist_token(token, expires_in_seconds=settings.jwt_access_token_expire_minutes * 60)

    # Close active session
    active_sessions = CaregiverSession.objects.filter(
        user_id=user_id,
        logout_at__isnull=True,
    )
    now = datetime.now(timezone.utc)
    active_sessions.update(logout_at=now)

    # Update user's last_logout
    User.objects.filter(id=user_id).update(last_logout=now)

    # Remove from Redis active sessions
    redis = get_redis()
    redis.hdel(f"active_sessions:{tenant_id}", user_id)

    # Audit log
    log_audit(
        tenant_id=tenant_id,
        user_id=user_id,
        action_type="user_logout",
        entity_type="user",
        entity_id=user_id,
        ip_address=ip_address,
    )


def refresh_access_token(refresh_token_str: str) -> dict:
    """Issue a new access token from a valid refresh token."""
    payload = decode_token(refresh_token_str)
    if payload.get("type") != "refresh":
        raise ValueError("Invalid token type")

    user_id = payload["user_id"]
    try:
        user = User.objects.select_related("tenant", "care_home").get(id=user_id)
    except User.DoesNotExist:
        raise ValueError("User not found")

    if not user.is_active:
        raise ValueError("Account is deactivated")

    token_payload = _build_token_payload(user)
    access_token = create_access_token(token_payload)

    return {"access_token": access_token}


def invite_caregiver(
    admin_user: dict,
    email: str,
    first_name: str = "",
    last_name: str = "",
) -> dict:
    """Admin invites a caregiver -- generates invite token and sends email."""
    if User.objects.filter(email=email).exists():
        raise ValueError("A user with this email already exists")

    invite_token = secrets.token_urlsafe(32)

    # Pre-create user with invite_token, inactive until accept
    user = User.objects.create(
        tenant_id=admin_user["tenant_id"],
        care_home_id=admin_user["care_home_id"],
        email=email,
        password_hash="",  # Set when invite is accepted
        first_name=first_name,
        last_name=last_name,
        role=UserRole.CAREGIVER,
        is_active=False,
        invite_token=invite_token,
    )

    # Get admin and care home names for email
    admin = User.objects.get(id=admin_user["user_id"])
    care_home = CareHome.objects.get(id=admin_user["care_home_id"])
    send_invite_email(email, invite_token, care_home.name, admin.full_name)

    # Audit log
    log_audit(
        tenant_id=admin_user["tenant_id"],
        user_id=admin_user["user_id"],
        action_type="caregiver_invited",
        entity_type="user",
        entity_id=str(user.id),
        after_json={"email": email},
    )

    return {"message": f"Invitation sent to {email}", "user_id": str(user.id)}


def accept_invite(invite_token: str, first_name: str, last_name: str, password: str) -> dict:
    """Caregiver accepts invite -- sets password and activates account."""
    try:
        user = User.objects.select_related("tenant", "care_home").get(
            invite_token=invite_token, is_active=False
        )
    except User.DoesNotExist:
        raise ValueError("Invalid or expired invitation")

    user.first_name = first_name
    user.last_name = last_name
    user.password_hash = hash_password(password)
    user.is_active = True
    user.invite_token = ""
    user.email_verified = True
    user.save()

    token_payload = _build_token_payload(user)
    access_token = create_access_token(token_payload)
    refresh_token = create_refresh_token(token_payload)

    log_audit(
        tenant_id=str(user.tenant_id),
        user_id=str(user.id),
        action_type="invite_accepted",
        entity_type="user",
        entity_id=str(user.id),
    )

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "user": user,
    }


def verify_email(token: str) -> bool:
    """Verify a user's email with their verification token."""
    try:
        user = User.objects.get(email_verification_token=token)
    except User.DoesNotExist:
        raise ValueError("Invalid verification token")

    user.email_verified = True
    user.email_verification_token = ""
    user.save(update_fields=["email_verified", "email_verification_token"])
    return True


def _build_token_payload(user: User) -> dict:
    """Build the JWT payload from a user object."""
    return {
        "user_id": str(user.id),
        "tenant_id": str(user.tenant_id),
        "care_home_id": str(user.care_home_id) if user.care_home_id else None,
        "email": user.email,
        "role": user.role,
    }


def _create_session(
    user: User,
    care_home,
    token: str,
    ip_address: Optional[str] = None,
    device_info: str = "",
) -> CaregiverSession:
    """Create a caregiver session record."""
    return CaregiverSession.objects.create(
        user=user,
        tenant=user.tenant,
        care_home=care_home or user.care_home,
        ip_address=ip_address,
        device_info=device_info,
        session_token=token[:50],  # Store truncated for reference, not the full token
    )
