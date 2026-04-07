"""Rate limiting middleware -- Redis-based, 100 req/min per user."""
import logging
import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.config import get_settings
from app.middleware.redis_client import get_redis

logger = logging.getLogger("careiq.ratelimit")
settings = get_settings()

PUBLIC_PATHS = {"/api/v1/health", "/api/docs", "/api/redoc", "/api/openapi.json"}


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Redis-based sliding-window rate limiter: N requests per minute per user/IP."""

    async def dispatch(self, request: Request, call_next) -> Response:
        path = request.url.path
        if any(path.startswith(p) for p in PUBLIC_PATHS):
            return await call_next(request)

        # Identify the requester: user_id if authenticated, else IP
        identifier = getattr(request.state, "user_id", None)
        if not identifier:
            identifier = request.client.host if request.client else "unknown"

        redis = get_redis()
        key = f"rate_limit:{identifier}"
        now = time.time()
        window_start = now - 60  # 1-minute window

        try:
            pipe = redis.pipeline()
            pipe.zremrangebyscore(key, 0, window_start)
            pipe.zcard(key)
            pipe.zadd(key, {str(now): now})
            pipe.expire(key, 70)  # slightly longer than window
            results = pipe.execute()

            request_count = results[1]

            if request_count >= settings.rate_limit_per_minute:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Rate limit exceeded. Try again later."},
                    headers={"Retry-After": "60"},
                )
        except Exception as e:
            logger.warning(f"Rate limiter error (allowing request): {e}")

        response = await call_next(request)
        return response
