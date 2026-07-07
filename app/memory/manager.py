"""
MemoryManager: Orchestrates session state, chat history, and context building.
Persistence is delegated to app.db.storage (PostgreSQL primary, JSON fallback).
"""

import json
import logging
import os
from typing import Any, Dict, List, Optional

from pydantic import BaseModel

from app.memory.storage import ChatHistoryStore, LongTermMemoryStore, UserMemoryProfile, _safe_session_id
from app.memory.processors import RecentMemoryWindow, ProfileSummaryBuilder, _detect_topic_from_query
from app.schemas.session_state import SessionState
from app.schemas.astrological_state import AstrologicalState
import app.db.storage as db_storage

logger = logging.getLogger("kundali.memory.manager")


# 1. Memory Context

class MemoryContext(BaseModel):
    """Aggregated structured context for the LLM."""
    session_state: Optional[SessionState] = None
    recent_messages: List[Dict[str, Any]] = []
    user_profile: Optional[UserMemoryProfile] = None
    astrological_state: Optional[AstrologicalState] = None
    chart_context: Optional[Dict[str, Any]] = None   # raw chart dict for dasha active_now lookup
    turn_count: int = 0
    has_history: bool = False
    has_profile: bool = False

    @property
    def user_name(self) -> Optional[str]:
        if self.session_state and hasattr(self.session_state, "user_name"):
            return self.session_state.user_name
        if self.user_profile and self.user_profile.name:
            return self.user_profile.name
        return None


class MemoryContextBuilder:
    """Assembles structured context from multiple stores."""

    def __init__(
        self,
        chat_store: Optional[ChatHistoryStore] = None,
        ltm_store: Optional[LongTermMemoryStore] = None,
        window_size: int = 8,
    ):
        self.chat_store = chat_store or ChatHistoryStore()
        self.ltm_store = ltm_store or LongTermMemoryStore()
        self.window_size = window_size
        self.profile_builder = ProfileSummaryBuilder()

    def build(
        self,
        session_id: str,
        session_state: Optional[SessionState] = None,
        astro_state: Optional[AstrologicalState] = None,
        chart_context: Optional[Dict[str, Any]] = None,
    ) -> MemoryContext:
        window = RecentMemoryWindow(self.chat_store, session_id, self.window_size).load()
        profile = self.ltm_store.load(session_id)
        return MemoryContext(
            session_state=session_state,
            astrological_state=astro_state,
            chart_context=chart_context,
            recent_messages=window.as_messages(),
            user_profile=profile,
            turn_count=window.turn_count(),
            has_history=not window.is_empty(),
            has_profile=profile.total_consultations > 0,
        )


# 2. LangChain Adapter

_SMALL_TALK: set[str] = {
    "hi", "hey", "hello", "hii", "helo", "helo", "sup", "yo", "howdy",
    "ok", "okay", "k", "kk", "alright",
    "thanks", "thank you", "thank u", "thx", "ty",
    "bye", "goodbye", "good bye", "cya",
    "namaste", "namaskar", "jai shri ram",
    "good morning", "good afternoon", "good evening", "good night",
    "how are you", "how r u", "how are u",
}


def _is_small_talk(text: Optional[str]) -> bool:
    if not text:
        return False
    normalized = text.lower().strip().rstrip("!?.,;:")
    return normalized in _SMALL_TALK or (len(normalized.split()) <= 3 and normalized in _SMALL_TALK)


def format_as_messages(
    system_prompt: str,
    mem_ctx: MemoryContext,
    reasoning: Optional[Dict[str, Any]] = None,
    tool_result: Optional[Dict[str, Any]] = None,
    user_input: Optional[str] = None,
) -> List[Dict[str, str]]:
    """Final formatting layer: context → OpenAI messages list."""
    messages: List[Dict[str, str]] = []

    # 1. Base System Prompt
    messages.append({"role": "system", "content": system_prompt})

    # 1b. Temporal grounding — MANDATORY; injected immediately after the system prompt
    #     so it overrides any training-data year assumptions before any other context.
    from app.core.temporal_context import get_temporal_block
    messages.append({"role": "system", "content": get_temporal_block()})

    # 2. User Profile Summary (Long-Term Memory) — topic-filtered for relevance
    topic_hint = _detect_topic_from_query(user_input)
    profile_block = ProfileSummaryBuilder().build(mem_ctx.user_profile, topic_hint=topic_hint)
    if profile_block:
        messages.append({"role": "system", "content": profile_block})

    # 3. Technical Context (Astro State + full dasha chain to Prana)
    if mem_ctx.astrological_state:
        from app.memory.processors import _build_astro_state_block
        dasha_active_now = (mem_ctx.chart_context or {}).get("dashas", {}).get("active_now")
        astro_block = _build_astro_state_block(mem_ctx.astrological_state, dasha_active_now)
        messages.append({"role": "system", "content": astro_block})

    # 3b. Full birth chart data — planet positions, houses, nakshatras
    if mem_ctx.chart_context:
        from app.memory.processors import _build_chart_data_block
        chart_block = _build_chart_data_block(mem_ctx.chart_context)
        if chart_block:
            messages.append({"role": "system", "content": chart_block})

    # 3c. Planetary aspects (Drishti) — which planets aspect which
    if mem_ctx.chart_context:
        from app.memory.processors import _build_aspects_block
        aspects_block = _build_aspects_block(mem_ctx.chart_context)
        if aspects_block:
            messages.append({"role": "system", "content": aspects_block})

    # 3e. Ashtakavarga house strength scores (SAV)
    if mem_ctx.chart_context:
        from app.memory.processors import _build_ashtakavarga_block
        ashtak_block = _build_ashtakavarga_block(mem_ctx.chart_context)
        if ashtak_block:
            messages.append({"role": "system", "content": ashtak_block})

    # 3f. Divisional charts — D9 (Navamsa) and D10 (Dasamsa) planet signs
    if mem_ctx.chart_context:
        from app.memory.processors import _build_divisional_summary_block
        div_block = _build_divisional_summary_block(mem_ctx.chart_context)
        if div_block:
            messages.append({"role": "system", "content": div_block})

    # 3g. Panchang — tithi, nakshatra, yoga, karana, muhurtas, sunrise/sunset
    if mem_ctx.chart_context:
        from app.memory.processors import _build_panchang_block
        panchang_block = _build_panchang_block(mem_ctx.chart_context)
        if panchang_block:
            messages.append({"role": "system", "content": panchang_block})

    # 3d. Explicit chart-ready guard — birth identity + top-line summary for the LLM
    if mem_ctx.chart_context:
        planets    = (mem_ctx.chart_context.get("birth_chart") or {}).get("planets", [])
        active_now = (mem_ctx.chart_context.get("dashas") or {}).get("active_now", {})
        meta       = mem_ctx.chart_context.get("meta") or {}

        def _planet_sign(name_lower: str) -> str:
            p = next((x for x in planets if name_lower in (x.get("name") or "").lower()), None)
            return (p.get("rashi") or {}).get("name", "?") if p else "?"

        sun_sign  = _planet_sign("sun")
        moon_sign = _planet_sign("moon")
        lagna     = _planet_sign("ascendant")
        maha      = active_now.get("mahadasha", "?")
        antar     = active_now.get("antardasha", "")
        antar_str = f" / {antar} AD" if antar else ""

        # Pull birth data from session_state (most reliable) or chart meta fallback
        ss        = mem_ctx.session_state
        dob_val   = (getattr(ss, "dob", None)         or meta.get("dob")  or "—")
        tob_val   = (getattr(ss, "tob", None)         or meta.get("tob")  or "—")
        place_val = (getattr(ss, "birth_place", None) or "—")
        name_val  = (getattr(ss, "user_name", None)   or "the native")

        messages.append({
            "role": "system",
            "content": (
                "[CHART IS LOADED — BIRTH DATA ON RECORD]\n"
                f"Native: {name_val} | DOB: {dob_val} | TOB: {tob_val} | Place: {place_val}\n"
                f"Sun: {sun_sign} | Moon: {moon_sign} | Lagna: {lagna} | Active Dasha: {maha} MD{antar_str}\n"
                "The native's complete birth chart is computed and stored. "
                "When asked about DOB, TOB, birth place, Sun sign, Moon sign, Lagna, planets, houses, "
                "or dashas — answer directly from the data above. "
                "NEVER ask the native for birth details — they are already recorded."
            ),
        })

    # 4. Conversation History (Recent Window)
    for turn in mem_ctx.recent_messages:
        role = turn.get("role", "user")
        content = turn.get("content", "")
        if content:
            messages.append({"role": role, "content": content})

    # 4b. Progressive depth instruction — prevents shallow repetition across turns
    if mem_ctx.turn_count >= 2:
        depth_directive = (
            "[CONVERSATION DEPTH DIRECTIVE]\n"
            f"This is turn {mem_ctx.turn_count} of the consultation. "
        )
        if mem_ctx.turn_count >= 6:
            depth_directive += (
                "This is a deep consultation. Build substantially on prior exchanges — "
                "do NOT repeat summaries already given. Introduce new chart layers: "
                "divisional charts (D9/D10), specific nakshatra qualities, yoga combinations, "
                "or timing predictions not yet discussed."
            )
        else:
            depth_directive += (
                "Build on what has already been discussed. Avoid repeating information "
                "already covered in earlier turns. Go one level deeper in analysis."
            )
        messages.append({"role": "system", "content": depth_directive})

    # 4c. Small-talk override — short-circuit before reasoning is injected
    if _is_small_talk(user_input):
        messages.append({
            "role": "system",
            "content": (
                "[CASUAL MESSAGE — DO NOT ANALYSE THE CHART]\n"
                "The user sent a casual greeting or short social message. "
                "Respond warmly and naturally in your persona — a brief, friendly reply. "
                "Do NOT quote chart data, dashas, planets, or astrological insights. "
                "Simply acknowledge them and invite them to ask a specific question about their chart."
            ),
        })
        if user_input:
            messages.append({"role": "user", "content": user_input})
        return messages

    # 5. Active Reasoning — inject deterministic insights from the Reasoner engine
    if reasoning:
        parts: list[str] = []

        # Structural trace (e.g. from ReasoningTrace object, rare path)
        if reasoning.get("trace"):
            parts.append(f"Trace:\n{reasoning['trace']}")

        # Primary path: Reasoner output dict (insights, confidence, conflicts)
        summary = reasoning.get("summary", "")
        confidence = reasoning.get("confidence_level", "")
        insights = reasoning.get("insights") or []
        conflicts = reasoning.get("conflict_notes") or []
        contradictions = reasoning.get("contradictions") or []

        if summary:
            parts.append(f"Summary: {summary}")
        if confidence:
            parts.append(f"Confidence: {confidence}")
        if insights:
            bullet_insights = "\n".join(f"  • {i}" for i in insights[:15])
            parts.append(f"Astrological Findings:\n{bullet_insights}")
        if conflicts:
            bullet_conflicts = "\n".join(f"  ⚠ {c}" for c in conflicts[:5])
            parts.append(f"Conflict Signals:\n{bullet_conflicts}")
        if contradictions:
            bullet_contra = "\n".join(f"  ↔ {c}" for c in contradictions[:3])
            parts.append(f"Structural Contradictions:\n{bullet_contra}")

        if parts:
            messages.append({
                "role": "system",
                "content": "[ASTROLOGICAL REASONING — use these facts to ground your response]\n\n" + "\n\n".join(parts),
            })

    # 6. Current Tool Result
    if tool_result:
        messages.append({"role": "system", "content": f"[TOOL RESULT]\n{tool_result}"})

    # 7. Final User Query
    if user_input:
        messages.append({"role": "user", "content": user_input})

    return messages


# 3. Memory Manager

class MemoryManager:
    """
    High-level facade for session state and history.

    Persistence is delegated to app.db.storage:
      - Async methods: PostgreSQL primary, JSON fallback.
      - Sync methods: JSON only (for backward-compat non-async callers).
    Context and agent-assignment files remain file-based (Phase 2+).
    """

    def __init__(
        self,
        data_dir: Optional[str] = None,
        chat_history_store: Optional[ChatHistoryStore] = None,
    ):
        from app.config import settings
        self._data_dir = data_dir or settings.SESSION_DIR
        os.makedirs(self._data_dir, exist_ok=True)
        # chat_store kept for MemoryContextBuilder / RecentMemoryWindow compatibility
        self.chat_store = chat_history_store or ChatHistoryStore()
        self._cache: Dict[str, Dict] = {}

    # ── Session State ──────────────────────────────────────────────────────────

    def get_session_state(self, session_id: str) -> Optional[Dict]:
        if session_id in self._cache:
            return self._cache[session_id]
        data = db_storage.load_session_sync(session_id)
        if data:
            self._cache[session_id] = data
        return data

    def set_session_state(self, session_id: str, state: Any) -> None:
        data = state.model_dump() if hasattr(state, "model_dump") else state
        self._cache[session_id] = data
        db_storage.save_session_sync(session_id, data)

    async def async_get_session_state(self, session_id: str) -> Optional[Dict]:
        if session_id in self._cache:
            return self._cache[session_id]
        data = await db_storage.load_session(session_id)
        if data:
            self._cache[session_id] = data
        return data

    async def async_set_session_state(self, session_id: str, state: Any) -> None:
        data = state.model_dump() if hasattr(state, "model_dump") else state
        self._cache[session_id] = data
        await db_storage.save_session(session_id, data)

    # ── Context — file-based (Phase 2+) ───────────────────────────────────────

    def get_context(self, session_id: str) -> Optional[Dict]:
        path = os.path.join(self._data_dir, f"{_safe_session_id(session_id)}_context.json")
        if not os.path.exists(path):
            return None
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            logger.error("[MemoryManager] Failed to read context for %s: %s", session_id, e)
            return None

    def set_context(self, session_id: str, context: Any) -> None:
        data = context.model_dump() if hasattr(context, "model_dump") else context
        path = os.path.join(self._data_dir, f"{_safe_session_id(session_id)}_context.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2, default=str)

    async def async_get_context(self, session_id: str) -> Optional[Dict]:
        from app.core.redis_client import get_redis
        redis = await get_redis()
        if redis:
            try:
                raw = await redis.get(f"kundali:context:{session_id}")
                return json.loads(raw) if raw else None
            except Exception as e:
                logger.warning("[MemoryManager] Redis context read failed: %s", e)
        return self.get_context(session_id)

    async def async_set_context(self, session_id: str, context: Any) -> None:
        from app.config import settings
        from app.core.redis_client import get_redis

        data = context.model_dump() if hasattr(context, "model_dump") else context
        redis = await get_redis()
        if redis:
            try:
                await redis.set(
                    f"kundali:context:{session_id}",
                    json.dumps(data, ensure_ascii=False, default=str),
                    ex=settings.CONTEXT_TTL,
                )
                return
            except Exception as e:
                logger.warning("[MemoryManager] Redis context write failed: %s", e)
        self.set_context(session_id, context)

    # ── Agent assignment — file-based (Phase 2+) ──────────────────────────────

    def get_agent(self, session_id: str) -> Optional[str]:
        path = os.path.join(self._data_dir, f"{_safe_session_id(session_id)}_agent.txt")
        if not os.path.exists(path):
            return None
        with open(path, "r", encoding="utf-8") as f:
            return f.read().strip()

    def set_agent(self, session_id: str, agent_id: str) -> None:
        path = os.path.join(self._data_dir, f"{_safe_session_id(session_id)}_agent.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(agent_id)

    async def async_get_agent(self, session_id: str) -> Optional[str]:
        from app.core.redis_client import get_redis
        redis = await get_redis()
        if redis:
            try:
                val = await redis.get(f"kundali:agent:{session_id}")
                return val
            except Exception as e:
                logger.warning("[MemoryManager] Redis agent read failed: %s", e)
        return self.get_agent(session_id)

    async def async_set_agent(self, session_id: str, agent_id: str) -> None:
        from app.config import settings
        from app.core.redis_client import get_redis

        redis = await get_redis()
        if redis:
            try:
                await redis.set(f"kundali:agent:{session_id}", agent_id, ex=settings.SESSION_TTL)
                return
            except Exception as e:
                logger.warning("[MemoryManager] Redis agent write failed: %s", e)
        self.set_agent(session_id, agent_id)

    # ── History helpers ────────────────────────────────────────────────────────

    def get_history(self, session_id: str) -> List[Dict[str, Any]]:
        """Sync — returns the last 8 turns from JSON file."""
        return db_storage.load_messages_sync(session_id)[-8:]

    async def async_get_history(self, session_id: str) -> List[Dict[str, Any]]:
        """Async — PostgreSQL primary, JSON fallback."""
        history = await db_storage.load_messages(session_id)
        return history[-8:]

    def save_message(
        self, session_id: str, user: str, assistant: str, agent_id: str = "system"
    ) -> None:
        """Sync — JSON only."""
        db_storage.save_message_sync(session_id, "user", user)
        db_storage.save_message_sync(session_id, "assistant", assistant, agent_id=agent_id)

    async def async_save_message(
        self, session_id: str, user: str, assistant: str, agent_id: str = "system"
    ) -> None:
        """Async — PostgreSQL primary (dual-write to JSON for backward compat)."""
        await db_storage.save_message(session_id, "user", user)
        await db_storage.save_message(session_id, "assistant", assistant, agent_id=agent_id)
