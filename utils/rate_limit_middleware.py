from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from utils.rate_limiter import InMemoryRateLimiter, RateLimitRule
from utils.settings import settings


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app):
        super().__init__(app)
        default_rule = RateLimitRule(
            max_requests=max(1, settings.rate_limit_ask_max_requests),
            window_seconds=max(1, settings.rate_limit_window_seconds),
        )
        self._limiter = InMemoryRateLimiter(default_rule=default_rule)

        self._ask_rule = RateLimitRule(
            max_requests=max(1, settings.rate_limit_ask_max_requests),
            window_seconds=max(1, settings.rate_limit_window_seconds),
        )
        self._upload_rule = RateLimitRule(
            max_requests=max(1, settings.rate_limit_upload_max_requests),
            window_seconds=max(1, settings.rate_limit_window_seconds),
        )

    async def dispatch(self, request: Request, call_next):
        if not settings.rate_limit_enabled:
            return await call_next(request)

        path = request.url.path
        if request.method == "POST" and path in {"/ask", "/upload"}:
            if path == "/ask":
                allowed, remaining = self._limiter.allow(request, scope="ask", rule=self._ask_rule)
                limit = self._ask_rule.max_requests
            else:
                allowed, remaining = self._limiter.allow(request, scope="upload", rule=self._upload_rule)
                limit = self._upload_rule.max_requests

            if not allowed:
                return JSONResponse(
                    status_code=429,
                    content={
                        "detail": "Rate limit exceeded",
                        "limit": limit,
                        "window_seconds": settings.rate_limit_window_seconds,
                    },
                    headers={
                        "X-RateLimit-Limit": str(limit),
                        "X-RateLimit-Remaining": str(0),
                    },
                )

            response = await call_next(request)
            response.headers["X-RateLimit-Limit"] = str(limit)
            response.headers["X-RateLimit-Remaining"] = str(remaining)
            return response

        return await call_next(request)
