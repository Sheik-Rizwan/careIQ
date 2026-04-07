"""Tenant context middleware -- sets PostgreSQL RLS context per request."""
import logging
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.middleware.auth import decode_token
from app.database import set_tenant_context, clear_tenant_context

logger = logging.getLogger("careiq.tenant")

# Paths that don't require tenant context
PUBLIC_PATHS = {
    "/api/v1/health",
    "/api/v1/auth/login",
    "/api/v1/auth/register",
    "/api/v1/auth/refresh",
    "/api/v1/auth/verify-email",
    "/api/v1/auth/reset-password",
    "/api/docs",
    "/api/redoc",
    "/api/openapi.json",
}


class TenantContextMiddleware(BaseHTTPMiddleware):
    """Extracts tenant_id from JWT and sets it as PostgreSQL session variable for RLS."""

    async def dispatch(self, request: Request, call_next) -> Response:
        path = request.url.path

        # Skip tenant context for public paths
        if any(path.startswith(p) for p in PUBLIC_PATHS):
            return await call_next(request)

        # Extract token from Authorization header
        auth_header = request.headers.get("authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]
            try:
                payload = decode_token(token)
                tenant_id = payload.get("tenant_id")
                if tenant_id:
                    set_tenant_context(tenant_id)
                    request.state.tenant_id = tenant_id
                    request.state.user_id = payload.get("user_id")
                    request.state.role = payload.get("role")
            except Exception:
                pass  # Auth middleware will handle invalid tokens

        try:
            response = await call_next(request)
        finally:
            clear_tenant_context()

        return response
