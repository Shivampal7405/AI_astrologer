"""
app/memory/storage.py — Combined storage and schema layer.

Storage strategy (automatic, no code change needed):
  • If Redis is reachable  → all reads/writes go through Redis (TTL-managed,
    concurrent-safe, works across multiple workers).
  • If Redis is unavailable → transparent fall-through to local JSON files
    (same behaviour as before).

Public API (async):
  ChatHistoryStore  .async_load_history()   .async_append_message()
  LongTermMemoryStore .async_load()          .async_save()
Sync API retained for backward compatibility.
"""

import json
import os
import logging
from typing import List, Dict, Optional
from datetime import datetime, timezone
from pydantic import BaseModel, Field

logger = logging.getLogger("kundali.memory.storage")


def _safe_session_id(session_id: str) -> str:
    """Sanitize session_id to prevent path traversal attacks."""
    return "".join(c if c.isalnum() or c in "-_" else "_" for c in session_id)

# 1. Extraction Schemas

class LifeEvent(BaseModel):
    """A significant life event surfaced during consultation."""
    event_type: str = Field(..., description="E.g. 'job_change', 'marriage', 'health_concern'")
    description: str = Field(..., description="Short factual summary of the event.")
    mentioned_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class EmotionalPattern(BaseModel):
    """Recurring emotional theme or concern observed across turns."""
    theme: str = Field(..., description="E.g. 'anxiety_about_future'")
    frequency: int = Field(default=1, description="Number of times this theme has surfaced.")
    last_seen: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class UserMemoryProfile(BaseModel):
    """The structured long-term memory for one user/session."""
    session_id: str
    tenant_id: str = "default"
    name: Optional[str] = None
    birth_details_confirmed: bool = False
    preferred_language: str = "en"
    preferred_agent: Optional[str] = None
    agent_interaction_counts: Dict[str, int] = Field(default_factory=dict)
    repeated_concerns: List[str] = Field(default_factory=list)
    life_events: List[LifeEvent] = Field(default_factory=list)
    emotional_patterns: List[EmotionalPattern] = Field(default_factory=list)
    total_consultations: int = 0
    last_consultation: Optional[str] = None
    topics_explored: List[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    last_updated: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


# 2. Short-Term History Store

class ChatHistoryStore:
    """
    Persistent, append-only, session-isolated chat history store.

    Async methods use Redis when available; sync methods always use files
    (for backward-compat with code that hasn't been async-ified yet).
    """

    def __init__(self, history_dir: str = None):
        from app.config import settings
        self._history_dir = os.path.abspath(history_dir or settings.CHAT_HISTORY_DIR)
        os.makedirs(self._history_dir, exist_ok=True)
        self._cache: Dict[str, List[Dict]] = {}

    # Sync (file-only)

    def load_history(self, session_id: str) -> List[Dict]:
        if session_id in self._cache:
            return self._cache[session_id]
        path = self._history_path(session_id)
        if not os.path.exists(path):
            return []
        try:
            with open(path, "r", encoding="utf-8") as f:
                history = json.load(f)
            self._cache[session_id] = history
            return history
        except Exception as e:
            logger.error("[ChatHistory] Corrupt file for %s: %s", session_id, e)
            return []

    def append_message(self, session_id: str, role: str, content: str, agent_id: str = "system") -> None:
        if role not in ("user", "assistant", "system"):
            raise ValueError(f"role must be 'user', 'assistant', or 'system', got: {role!r}")
        history = self.load_history(session_id)
        turn = {
            "role": role,
            "content": content,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "agent_id": agent_id,
        }
        history.append(turn)
        self._cache[session_id] = history
        self._write_to_disk(session_id, history)

    def clear_history(self, session_id: str) -> None:
        self._cache.pop(session_id, None)
        path = self._history_path(session_id)
        if os.path.exists(path):
            os.remove(path)

    def get_turn_count(self, session_id: str) -> int:
        return len(self.load_history(session_id))

    # Async (Redis → file fallback)

    async def async_load_history(self, session_id: str) -> List[Dict]:
        from app.core.redis_client import get_redis
        redis = await get_redis()
        if redis:
            try:
                raw = await redis.get(f"kundali:history:{session_id}")
                if raw:
                    return json.loads(raw)
                return []
            except Exception as e:
                logger.warning("[ChatHistory] Redis read failed, using file: %s", e)
        return self.load_history(session_id)

    async def async_append_message(
        self, session_id: str, role: str, content: str, agent_id: str = "system"
    ) -> None:
        from app.config import settings
        from app.core.redis_client import get_redis

        if role not in ("user", "assistant", "system"):
            raise ValueError(f"role must be 'user', 'assistant', or 'system', got: {role!r}")

        turn = {
            "role": role,
            "content": content,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "agent_id": agent_id,
        }

        redis = await get_redis()
        if redis:
            try:
                history = await self.async_load_history(session_id)
                history.append(turn)
                await redis.set(
                    f"kundali:history:{session_id}",
                    json.dumps(history, ensure_ascii=False),
                    ex=settings.CHAT_TTL,
                )
                return
            except Exception as e:
                logger.warning("[ChatHistory] Redis write failed, using file: %s", e)

        # Fallback to sync file write
        self.append_message(session_id, role, content, agent_id)

    # Internal

    def _history_path(self, session_id: str) -> str:
        return os.path.join(self._history_dir, f"{_safe_session_id(session_id)}.json")

    def _write_to_disk(self, session_id: str, history: List[Dict]) -> None:
        path = self._history_path(session_id)
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(history, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error("[ChatHistory] Failed to write %s: %s", session_id, e)


# 3. Long-Term Memory Store

class LongTermMemoryStore:
    """
    File-backed key-value store for UserMemoryProfile objects.
    Async methods use Redis when available.

    _cache is class-level so all instances in the same process share one
    warm cache regardless of how many LongTermMemoryStore objects are created.
    """

    _cache: Dict[str, "UserMemoryProfile"] = {}   # class-level shared cache

    def __init__(self, store_dir: str = None):
        from app.config import settings
        self._store_dir = os.path.abspath(store_dir or settings.LTM_DIR)
        os.makedirs(self._store_dir, exist_ok=True)

    # Sync (file-only)

    def load(self, session_id: str, tenant_id: str = "default") -> UserMemoryProfile:
        key = self._key(session_id, tenant_id)
        if key in self._cache:
            return self._cache[key]
        profile = self._read_from_disk(session_id, tenant_id)
        self._cache[key] = profile
        return profile

    def save(self, profile: UserMemoryProfile) -> None:
        key = self._key(profile.session_id, profile.tenant_id)
        profile.last_updated = datetime.now(timezone.utc).isoformat()
        self._cache[key] = profile
        self._write_to_disk(profile)

    def cache_update(self, profile: UserMemoryProfile) -> None:
        """Update in-memory cache only — no disk write. Use when DB handles persistence."""
        key = self._key(profile.session_id, profile.tenant_id)
        profile.last_updated = datetime.now(timezone.utc).isoformat()
        self._cache[key] = profile

    def get_summary(self, session_id: str, tenant_id: str = "default") -> dict:
        profile = self.load(session_id, tenant_id)
        return {
            "preferred_agent":    profile.preferred_agent,
            "repeated_concerns":  profile.repeated_concerns,
            "topics_explored":    profile.topics_explored,
            "life_events":        [e.event_type for e in profile.life_events],
            "emotional_patterns": [
                {"theme": p.theme, "frequency": p.frequency}
                for p in profile.emotional_patterns
                if p.frequency >= 2
            ],
            "total_consultations": profile.total_consultations,
        }

    # Async (Redis → file fallback)

    async def async_load(self, session_id: str, tenant_id: str = "default") -> UserMemoryProfile:
        from app.core.redis_client import get_redis
        redis = await get_redis()
        if redis:
            try:
                raw = await redis.get(f"kundali:ltm:{tenant_id}:{session_id}")
                if raw:
                    data = json.loads(raw)
                    profile = UserMemoryProfile(**data)
                    self._cache[self._key(session_id, tenant_id)] = profile
                    return profile
            except Exception as e:
                logger.warning("[LTM] Redis read failed, using file: %s", e)
        return self.load(session_id, tenant_id)

    async def async_save(self, profile: UserMemoryProfile) -> None:
        from app.config import settings
        from app.core.redis_client import get_redis

        profile.last_updated = datetime.now(timezone.utc).isoformat()
        self._cache[self._key(profile.session_id, profile.tenant_id)] = profile

        redis = await get_redis()
        if redis:
            try:
                await redis.set(
                    f"kundali:ltm:{profile.tenant_id}:{profile.session_id}",
                    json.dumps(profile.model_dump(), ensure_ascii=False, default=str),
                    ex=settings.LTM_TTL,
                )
                return
            except Exception as e:
                logger.warning("[LTM] Redis write failed, using file: %s", e)

        self._write_to_disk(profile)

    # Internal

    def _key(self, session_id: str, tenant_id: str) -> str:
        return f"{tenant_id}:{session_id}"

    def _profile_path(self, session_id: str, tenant_id: str) -> str:
        return os.path.join(
            self._store_dir,
            f"{_safe_session_id(tenant_id)}__{_safe_session_id(session_id)}.json",
        )

    def _read_from_disk(self, session_id: str, tenant_id: str) -> UserMemoryProfile:
        path = self._profile_path(session_id, tenant_id)
        if not os.path.exists(path):
            return UserMemoryProfile(session_id=session_id, tenant_id=tenant_id)
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return UserMemoryProfile(**data)
        except (json.JSONDecodeError, OSError) as e:
            logger.error("[LongTermMemory] Failed to read profile for %s: %s", session_id, e)
            return UserMemoryProfile(session_id=session_id, tenant_id=tenant_id)

    def _write_to_disk(self, profile: UserMemoryProfile) -> None:
        path = self._profile_path(profile.session_id, profile.tenant_id)
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(profile.model_dump(), f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error("[LongTermMemory] Failed to write %s: %s", profile.session_id, e)
