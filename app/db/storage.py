"""
app/db/storage.py — Unified hybrid persistence layer.

Architecture:
    PostgreSQL  → primary (async)
    Local JSON  → fallback / dual-write safety net

Public API
----------
Async (tries PG first, falls back to JSON):
    save_message(session_id, role, content, agent_id)
    load_messages(session_id) -> list[dict]
    save_session(session_id, state)
    load_session(session_id) -> dict | None

Sync (always JSON — for callers that cannot be async):
    save_message_sync(session_id, role, content, agent_id)
    load_messages_sync(session_id) -> list[dict]
    save_session_sync(session_id, state)
    load_session_sync(session_id) -> dict | None

Business logic is storage-agnostic; import only these functions.
"""

import json
import logging
import os
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select, text

from app.config import settings
from app.db.models import MemoryProfile, Message, Session
from app.db.session import get_session_factory
from app.memory.storage import ChatHistoryStore, UserMemoryProfile, _safe_session_id

logger = logging.getLogger("kundali.db.storage")

# ── JSON fallback directories ──────────────────────────────────────────────────
# Paths are read lazily from settings so env vars are honoured at runtime.

_chat_store = ChatHistoryStore()  # dir resolved from settings.CHAT_HISTORY_DIR


def _session_dir() -> str:
    """Return the session-contexts directory, creating it on first access."""
    path = settings.SESSION_DIR
    os.makedirs(path, exist_ok=True)
    return path


# ── Internal helpers ───────────────────────────────────────────────────────────

def _fallback_enabled() -> bool:
    return settings.DB_FALLBACK_TO_LOCAL


async def _pg_session():
    """Yield an AsyncSession, or raise RuntimeError if PG is not configured."""
    factory = get_session_factory()
    if factory is None:
        raise RuntimeError("PostgreSQL not configured (DATABASE_URL is empty).")
    return factory


async def _pg_reachable() -> bool:
    """Quick connectivity check — returns False on any error."""
    try:
        factory = get_session_factory()
        if factory is None:
            return False
        async with factory() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


# ── Session file-fallback helpers ──────────────────────────────────────────────

def _session_path(session_id: str) -> str:
    return os.path.join(_session_dir(), f"{_safe_session_id(session_id)}.json")


def _read_session_file(session_id: str) -> dict | None:
    path = _session_path(session_id)
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError) as e:
        logger.error("[storage] session file read error %s: %s", session_id, e)
        return None


def _write_session_file(session_id: str, data: dict) -> None:
    path = _session_path(session_id)
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2, default=str)
    except OSError as e:
        logger.error("[storage] session file write error %s: %s", session_id, e)


# ── Async public API ───────────────────────────────────────────────────────────

async def save_message(
    session_id: str,
    role: str,
    content: str,
    agent_id: str = "system",
) -> None:
    """
    Persist one message.
    Writes to PostgreSQL when available; falls back to JSON only on failure.
    """
    factory = get_session_factory()
    if factory is not None:
        try:
            async with factory() as db:
                db.add(
                    Message(
                        session_id=session_id,
                        role=role,
                        content=content,
                        agent_id=agent_id,
                        timestamp=datetime.now(timezone.utc),
                    )
                )
                await db.commit()
            return  # DB write succeeded — skip JSON
        except Exception as e:
            logger.warning("[storage] PG save_message failed, falling back to JSON: %s", e)

    # JSON fallback — only reached when DB is unavailable or errored
    if _fallback_enabled():
        _chat_store.append_message(session_id, role, content, agent_id)


async def load_messages(session_id: str) -> list[dict]:
    """
    Load all messages for a session, ordered by timestamp.
    Tries PostgreSQL first; falls back to JSON file.
    """
    factory = get_session_factory()
    if factory is not None:
        try:
            async with factory() as db:
                result = await db.execute(
                    select(Message)
                    .where(Message.session_id == session_id)
                    .order_by(Message.timestamp)
                )
                rows = result.scalars().all()
                if rows:
                    return [
                        {
                            "role": m.role,
                            "content": m.content,
                            "timestamp": m.timestamp.isoformat(),
                            "agent_id": m.agent_id,
                        }
                        for m in rows
                    ]
        except Exception as e:
            logger.warning("[storage] PG load_messages failed (JSON fallback): %s", e)

    if _fallback_enabled():
        return _chat_store.load_history(session_id)
    return []


async def save_session(session_id: str, state: Any) -> None:
    """
    Persist session state dict.
    Writes to PostgreSQL when available; falls back to JSON only on failure.
    """
    data = state.model_dump() if hasattr(state, "model_dump") else dict(state)

    factory = get_session_factory()
    if factory is not None:
        state_json = json.dumps(data, ensure_ascii=False, default=str)
        user_name = data.get("user_name") or data.get("name")
        chart_ready = bool(data.get("chart_ready", False))
        try:
            async with factory() as db:
                existing = await db.get(Session, session_id)
                if existing:
                    existing.state = state_json
                    existing.user_name = user_name
                    existing.chart_ready = chart_ready
                    existing.updated_at = datetime.now(timezone.utc)
                else:
                    db.add(
                        Session(
                            session_id=session_id,
                            user_name=user_name,
                            state=state_json,
                            chart_ready=chart_ready,
                        )
                    )
                await db.commit()
            return  # DB write succeeded — skip JSON
        except Exception as e:
            logger.warning("[storage] PG save_session failed, falling back to JSON: %s", e)

    # JSON fallback — only reached when DB is unavailable or errored
    if _fallback_enabled():
        _write_session_file(session_id, data)


async def load_session(session_id: str) -> dict | None:
    """
    Load session state. Tries PostgreSQL first; falls back to JSON file.
    Returns the state dict, or None if not found.
    """
    factory = get_session_factory()
    if factory is not None:
        try:
            async with factory() as db:
                row = await db.get(Session, session_id)
                if row and row.state:
                    return json.loads(row.state)
        except Exception as e:
            logger.warning("[storage] PG load_session failed (JSON fallback): %s", e)

    if _fallback_enabled():
        return _read_session_file(session_id)
    return None


# ── Long-term memory (memory_profiles) ────────────────────────────────────────

def _ltm_dir() -> str:
    path = settings.LTM_DIR
    os.makedirs(path, exist_ok=True)
    return path


def _ltm_profile_path(session_id: str) -> str:
    return os.path.join(_ltm_dir(), f"{_safe_session_id(session_id)}.json")


def _read_ltm_file(session_id: str) -> dict | None:
    path = _ltm_profile_path(session_id)
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError) as e:
        logger.error("[storage] ltm file read error %s: %s", session_id, e)
        return None


def _write_ltm_file(session_id: str, data: dict) -> None:
    path = _ltm_profile_path(session_id)
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2, default=str)
    except OSError as e:
        logger.error("[storage] ltm file write error %s: %s", session_id, e)


async def save_memory_profile(session_id: str, profile: UserMemoryProfile) -> None:
    """
    Persist a UserMemoryProfile.
    Writes to PostgreSQL when available; falls back to JSON only on failure.
    """
    data = profile.model_dump()

    factory = get_session_factory()
    if factory is None:
        _write_ltm_file(session_id, data)
        return

    try:
        async with factory() as db:
            existing = await db.execute(
                select(MemoryProfile).where(MemoryProfile.session_id == session_id)
            )
            row = existing.scalar_one_or_none()
            now = datetime.now(timezone.utc)
            if row:
                row.name = data.get("name")
                row.preferred_language = data.get("preferred_language", "en")
                row.preferred_agent = data.get("preferred_agent")
                row.total_consultations = data.get("total_consultations", 0)
                row.repeated_concerns = data.get("repeated_concerns", [])
                row.topics_explored = data.get("topics_explored", [])
                row.emotional_patterns = [
                    e if isinstance(e, dict) else e.model_dump()
                    for e in data.get("emotional_patterns", [])
                ]
                row.life_events = [
                    e if isinstance(e, dict) else e.model_dump()
                    for e in data.get("life_events", [])
                ]
                row.agent_interaction_counts = data.get("agent_interaction_counts", {})
                row.last_consultation = data.get("last_consultation")
                row.updated_at = now
            else:
                db.add(
                    MemoryProfile(
                        session_id=session_id,
                        name=data.get("name"),
                        preferred_language=data.get("preferred_language", "en"),
                        preferred_agent=data.get("preferred_agent"),
                        total_consultations=data.get("total_consultations", 0),
                        repeated_concerns=data.get("repeated_concerns", []),
                        topics_explored=data.get("topics_explored", []),
                        emotional_patterns=[
                            e if isinstance(e, dict) else e.model_dump()
                            for e in data.get("emotional_patterns", [])
                        ],
                        life_events=[
                            e if isinstance(e, dict) else e.model_dump()
                            for e in data.get("life_events", [])
                        ],
                        agent_interaction_counts=data.get("agent_interaction_counts", {}),
                        last_consultation=data.get("last_consultation"),
                    )
                )
            await db.commit()
            return  # DB write succeeded — skip JSON
    except Exception as e:
        logger.warning("[storage] PG save_memory_profile failed, falling back to JSON: %s", e)

    # JSON fallback — only reached when DB errored
    if _fallback_enabled():
        _write_ltm_file(session_id, data)


async def load_memory_profile(session_id: str) -> dict | None:
    """
    Load a UserMemoryProfile. Tries PostgreSQL first; falls back to JSON file.
    Returns raw dict (caller reconstructs UserMemoryProfile).
    """
    factory = get_session_factory()
    if factory is not None:
        try:
            async with factory() as db:
                result = await db.execute(
                    select(MemoryProfile).where(MemoryProfile.session_id == session_id)
                )
                row = result.scalar_one_or_none()
                if row:
                    return {
                        "session_id": row.session_id,
                        "name": row.name,
                        "preferred_language": row.preferred_language,
                        "preferred_agent": row.preferred_agent,
                        "total_consultations": row.total_consultations,
                        "repeated_concerns": row.repeated_concerns or [],
                        "topics_explored": row.topics_explored or [],
                        "emotional_patterns": row.emotional_patterns or [],
                        "life_events": row.life_events or [],
                        "agent_interaction_counts": row.agent_interaction_counts or {},
                        "last_consultation": row.last_consultation,
                        "created_at": row.created_at.isoformat() if row.created_at else None,
                        "last_updated": row.updated_at.isoformat() if row.updated_at else None,
                    }
        except Exception as e:
            logger.warning("[storage] PG load_memory_profile failed (JSON fallback): %s", e)

    if _fallback_enabled():
        return _read_ltm_file(session_id)
    return None


def save_memory_profile_sync(session_id: str, profile: UserMemoryProfile) -> None:
    """Sync write — JSON only. Use for non-async callers (e.g., thread-pool tasks)."""
    data = profile.model_dump()
    _write_ltm_file(session_id, data)


def load_memory_profile_sync(session_id: str) -> dict | None:
    """Sync read — JSON only."""
    return _read_ltm_file(session_id)


# ── Sync public API (file-only) ────────────────────────────────────────────────

def save_message_sync(
    session_id: str,
    role: str,
    content: str,
    agent_id: str = "system",
) -> None:
    """Sync write — JSON only. Use for non-async callers."""
    _chat_store.append_message(session_id, role, content, agent_id)


def load_messages_sync(session_id: str) -> list[dict]:
    """Sync read — JSON only. Use for non-async callers."""
    return _chat_store.load_history(session_id)


def save_session_sync(session_id: str, state: Any) -> None:
    """Sync write — JSON only. Use for non-async callers."""
    data = state.model_dump() if hasattr(state, "model_dump") else dict(state)
    _write_session_file(session_id, data)


def load_session_sync(session_id: str) -> dict | None:
    """Sync read — JSON only. Use for non-async callers."""
    return _read_session_file(session_id)
