"""
app/core/redis_client.py — Async Redis connection pool.

Usage
-----
    from app.core.redis_client import get_redis, close_redis

    redis = await get_redis()
    if redis:
        await redis.set("key", "value", ex=3600)
    else:
        # fall back to local file storage (automatic — callers check for None)

Design
------
- Single lazily-initialised pool shared across the process.
- Returns ``None`` if REDIS_URL is unset or Redis is unreachable so every
  caller can degrade gracefully to file-based storage.
- ``close_redis()`` is called from the FastAPI lifespan shutdown hook.
"""

import logging
from typing import Optional

logger = logging.getLogger("kundali.redis")

_redis: Optional["redis.asyncio.Redis"] = None  # type: ignore[name-defined]
_attempted: bool = False  # avoid retrying every request after a failed init


async def get_redis():
    """
    Return the shared async Redis client, or ``None`` if unavailable.

    Thread-safe: the event-loop is single-threaded, so no lock is needed.
    """
    global _redis, _attempted

    if _redis is not None:
        return _redis

    if _attempted:
        return None  # already failed — don't retry on every request

    _attempted = True

    from app.config import settings  # local import avoids circular dependency
    if not settings.REDIS_URL:
        logger.info("REDIS_URL not set — using file-based storage")
        return None

    try:
        import redis.asyncio as aioredis  # only imported when Redis is wanted

        client = aioredis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
            max_connections=20,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
        await client.ping()
        _redis = client
        logger.info("Redis connected: %s", settings.REDIS_URL)
    except ImportError:
        logger.warning(
            "redis[asyncio] not installed — run `pip install redis[asyncio]`. "
            "Falling back to file-based storage."
        )
    except Exception as exc:
        logger.warning(
            "Redis unavailable (%s) — falling back to file-based storage", exc
        )

    return _redis


async def close_redis() -> None:
    """Close the connection pool. Called on app shutdown."""
    global _redis, _attempted
    if _redis is not None:
        try:
            await _redis.aclose()
            logger.info("Redis connection closed.")
        except Exception:
            pass
        finally:
            _redis = None
            _attempted = False
