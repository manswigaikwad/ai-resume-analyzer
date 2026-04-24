import time
from dataclasses import dataclass

from cachetools import TTLCache
from fastapi import Request


@dataclass(frozen=True)
class RateLimitRule:
    max_requests: int
    window_seconds: int


class InMemoryRateLimiter:
    def __init__(self, default_rule: RateLimitRule):
        self._default_rule = default_rule
        self._counters = TTLCache(maxsize=100_000, ttl=default_rule.window_seconds)

    def _key(self, request: Request, scope: str) -> str:
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            ip = forwarded_for.split(",")[0].strip()
        else:
            ip = request.client.host if request.client else "unknown"
        return f"{scope}:{ip}"

    def allow(self, request: Request, scope: str, rule: RateLimitRule | None = None) -> tuple[bool, int]:
        rule = rule or self._default_rule
        k = self._key(request, scope)
        now = time.time()

        entry = self._counters.get(k)
        if not entry:
            self._counters[k] = {"count": 1, "start": now, "max": rule.max_requests}
            return True, rule.max_requests - 1

        entry["count"] += 1
        remaining = max(0, rule.max_requests - entry["count"])
        allowed = entry["count"] <= rule.max_requests
        return allowed, remaining
