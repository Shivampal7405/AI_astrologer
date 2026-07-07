"""
app/middleware/rate_limiting.py — Sliding-window rate limiting middleware.

Backend priority:
  1. Redis  — atomic ZSET pipeline; works across multiple workers/processes.
  2. In-memory — single-process fallback (same behaviour as before Redis).

No code change is needed to switch: if Redis is reachable (REDIS_URL set)
it is used automatically; otherwise the in-memory engine takes over.
"""

import logging
import time
from typing import Dict, List, Optional

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.schemas.api.chat_response import ErrorResponse

logger = logging.getLogger("kundali.rate_limiting")

# Core rate-limit logic


class RateLimiter:
    """
    Sliding-window rate limiter.

    Uses Redis ZSET atomically when available; falls back to an in-process
    dict otherwise (single-worker only — not safe across multiple processes).
    """

    def __init__(self, limit: int = 60, window_seconds: int = 60) -> None:
        self.limit = limit
        self.window_seconds = window_seconds

        # In-memory fallback state
        self._history: Dict[str, List[float]] = {}
        self._MAX_IPS = 10_000  # cap to prevent memory leak

    async def is_allowed(self, client_ip: str) -> bool:
        # --- Try Redis first -------------------------------------------
        try:
            from app.core.redis_client import get_redis
            redis = await get_redis()
            if redis is not None:
                return await self._redis_check(redis, client_ip)
        except Exception as exc:
            logger.warning("[RateLimit] Redis check failed, using in-memory: %s", exc)

        # --- Fallback: in-memory sliding window -----------------------
        return self._memory_check(client_ip)

    # Redis/Memory check helpers

    async def _redis_check(self, redis, client_ip: str) -> bool:
        """Atomic sliding-window check using a Redis sorted set."""
        now = time.time()
        key = f"kundali:ratelimit:{client_ip}"
        cutoff = now - self.window_seconds

        pipe = redis.pipeline()
        pipe.zremrangebyscore(key, 0, cutoff)        # drop stale entries
        pipe.zadd(key, {str(now): now})              # record this request
        pipe.zcard(key)                              # count in window
        pipe.expire(key, self.window_seconds)        # auto-expire key
        results = await pipe.execute()

        count = results[2]  # zcard result
        if count > self.limit:
            # We already added the request — remove it so we don't penalise
            # the client for a request that was rejected.
            await redis.zrem(key, str(now))
            return False
        return True

    def _memory_check(self, client_ip: str) -> bool:
        """Single-process fallback with FIFO eviction."""
        now = time.time()
        cutoff = now - self.window_seconds
        timestamps = self._history.get(client_ip, [])
        pruned = [t for t in timestamps if t > cutoff]

        # Evict oldest IP if cache is full (prevents memory leak)
        if client_ip not in self._history and len(self._history) >= self._MAX_IPS:
            first_key = next(iter(self._history))
            del self._history[first_key]

        if len(pruned) >= self.limit:
            self._history[client_ip] = pruned
            return False

        pruned.append(now)
        self._history[client_ip] = pruned
        return True


# Middleware


class RateLimitingMiddleware(BaseHTTPMiddleware):
    """
    Lightweight rate-limiting middleware that throttles public API endpoints
    by client IP using a sliding-window threshold.
    """

    def __init__(
        self,
        app,
        limit: int = 60,
        window_seconds: int = 60,
        exempt_paths: Optional[List[str]] = None,
    ) -> None:
        super().__init__(app)
        self.limiter = RateLimiter(limit, window_seconds)
        self.exempt_paths = exempt_paths or ["/health", "/docs", "/openapi.json", "/redoc"]

    async def dispatch(self, request: Request, call_next) -> Response:
        path = request.url.path
        if any(path.startswith(p) for p in self.exempt_paths):
            return await call_next(request)

        # Honour X-Forwarded-For when behind a proxy / load-balancer
        forwarded_for = request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        client_ip = forwarded_for or (request.client.host if request.client else "127.0.0.1")

        allowed = await self.limiter.is_allowed(client_ip)
        if not allowed:
            logger.warning(
                "[RateLimit] Exceeded — ip=%s path=%s limit=%d/%ds",
                client_ip, path, self.limiter.limit, self.limiter.window_seconds,
            )
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content=ErrorResponse(
                    message="Too many requests. Please slow down and try again.",
                    error_code="RATE_LIMIT_EXCEEDED",
                ).model_dump(),
            )

        return await call_next(request)
