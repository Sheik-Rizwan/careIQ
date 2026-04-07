"""
Email utility -- SendGrid integration for verification, invites, and alerts.
"""
import logging
from typing import Optional

from app.config import get_settings

logger = logging.getLogger("careiq.email")
settings = get_settings()


def send_email(
    to_email: str,
    subject: str,
    html_content: str,
    from_email: Optional[str] = None,
    from_name: Optional[str] = None,
) -> bool:
    """Send an email via SendGrid. Returns True on success, False on failure."""
    try:
        if not settings.sendgrid_api_key:
            logger.warning(
                f"SendGrid not configured. Email to {to_email} not sent. "
                f"Subject: {subject}"
            )
            return False

        from sendgrid import SendGridAPIClient
        from sendgrid.helpers.mail import Mail

        message = Mail(
            from_email=(from_email or settings.email_from_address, from_name or settings.email_from_name),
            to_emails=to_email,
            subject=subject,
            html_content=html_content,
        )
        sg = SendGridAPIClient(settings.sendgrid_api_key)
        response = sg.send(message)
        logger.info(f"Email sent to {to_email}: status {response.status_code}")
        return response.status_code in (200, 201, 202)
    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {e}")
        return False


def send_verification_email(email: str, token: str) -> bool:
    """Send email verification link."""
    verify_url = f"{settings.frontend_url}/api/v1/auth/verify-email/{token}"
    html = f"""
    <div style="font-family: 'Inter', Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <div style="background: linear-gradient(135deg, #00A76F 0%, #007B55 100%); padding: 40px; border-radius: 16px 16px 0 0;">
            <h1 style="color: white; margin: 0;">Welcome to CareIQ</h1>
        </div>
        <div style="background: #f8f9fa; padding: 40px; border-radius: 0 0 16px 16px;">
            <p style="color: #333; font-size: 16px;">Please verify your email address to activate your account.</p>
            <a href="{verify_url}" style="display: inline-block; background: #00A76F; color: white; padding: 14px 32px; border-radius: 8px; text-decoration: none; font-weight: 600; margin: 20px 0;">
                Verify Email
            </a>
            <p style="color: #666; font-size: 14px;">If the button doesn't work, copy this link:<br>{verify_url}</p>
        </div>
    </div>
    """
    return send_email(email, "Verify your CareIQ account", html)


def send_invite_email(email: str, invite_token: str, care_home_name: str, inviter_name: str) -> bool:
    """Send caregiver invite email."""
    invite_url = f"{settings.frontend_url}/accept-invite/{invite_token}"
    html = f"""
    <div style="font-family: 'Inter', Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <div style="background: linear-gradient(135deg, #00A76F 0%, #007B55 100%); padding: 40px; border-radius: 16px 16px 0 0;">
            <h1 style="color: white; margin: 0;">You're Invited!</h1>
        </div>
        <div style="background: #f8f9fa; padding: 40px; border-radius: 0 0 16px 16px;">
            <p style="color: #333; font-size: 16px;">
                <strong>{inviter_name}</strong> has invited you to join <strong>{care_home_name}</strong> on CareIQ.
            </p>
            <a href="{invite_url}" style="display: inline-block; background: #00A76F; color: white; padding: 14px 32px; border-radius: 8px; text-decoration: none; font-weight: 600; margin: 20px 0;">
                Accept Invitation
            </a>
            <p style="color: #666; font-size: 14px;">This invitation expires in 7 days.</p>
        </div>
    </div>
    """
    return send_email(email, f"Join {care_home_name} on CareIQ", html)


def send_password_reset_email(email: str, token: str) -> bool:
    """Send password reset link."""
    reset_url = f"{settings.frontend_url}/reset-password/{token}"
    html = f"""
    <div style="font-family: 'Inter', Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <div style="background: linear-gradient(135deg, #00A76F 0%, #007B55 100%); padding: 40px; border-radius: 16px 16px 0 0;">
            <h1 style="color: white; margin: 0;">Reset Password</h1>
        </div>
        <div style="background: #f8f9fa; padding: 40px; border-radius: 0 0 16px 16px;">
            <p style="color: #333; font-size: 16px;">Click the button below to reset your password.</p>
            <a href="{reset_url}" style="display: inline-block; background: #00A76F; color: white; padding: 14px 32px; border-radius: 8px; text-decoration: none; font-weight: 600; margin: 20px 0;">
                Reset Password
            </a>
            <p style="color: #666; font-size: 14px;">This link expires in 1 hour. If you didn't request a reset, ignore this email.</p>
        </div>
    </div>
    """
    return send_email(email, "Reset your CareIQ password", html)


def send_backup_failure_alert(admin_email: str, tenant_name: str, error: str) -> bool:
    """Alert admin when a backup fails."""
    html = f"""
    <div style="font-family: 'Inter', Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <div style="background: #FF4842; padding: 40px; border-radius: 16px 16px 0 0;">
            <h1 style="color: white; margin: 0;">⚠️ Backup Failed</h1>
        </div>
        <div style="background: #f8f9fa; padding: 40px; border-radius: 0 0 16px 16px;">
            <p style="color: #333;">A backup for <strong>{tenant_name}</strong> has failed.</p>
            <p style="color: #FF4842; background: #fff0f0; padding: 16px; border-radius: 8px; font-family: monospace;">
                {error}
            </p>
            <p style="color: #666;">Please check your admin dashboard for details.</p>
        </div>
    </div>
    """
    return send_email(admin_email, f"CareIQ Backup Failed: {tenant_name}", html)
