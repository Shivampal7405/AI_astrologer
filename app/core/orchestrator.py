"""
Orchestrator: System brain for session flow control and agent delegation.
Coordinates onboarding, context assembly, and agent execution loops.
Strictly stateless: delegates computation to registry and storage to memory.
"""

import asyncio
import logging
import time
import weakref
from typing import Any, Dict, List, Optional, Tuple

# Per-session locks to make context creation atomic.
# WeakValueDictionary: lock is GC-collected once the session is gone.
_session_locks: weakref.WeakValueDictionary = weakref.WeakValueDictionary()

from app.memory import MemoryManager
from app.core.astrological_state_builder import AstrologicalStateBuilder
from app.core.context_builder import BaseContextBuilder
from app.schemas.session_state import SessionState, OnboardingStage
from app.core.onboarding_manager import OnboardingManager
from app.schemas.base_context import BaseContext
from app.schemas.request_context import RequestContext
from app.agents.registry import AgentRegistry as _DynamicAgentRegistry
from app.tools.registry import ToolRegistry

logger = logging.getLogger("kundali.orchestrator")

_ASK_FOR_BIRTH_DATA = (
    "To provide accurate astrological guidance, I need your birth details:\n"
    "  • Date of birth (DD/MM/YYYY)\n"
    "  • Time of birth (HH:MM)\n"
    "  • Place of birth (city name)\n\n"
    "Please share these and we can begin your reading."
)


class Orchestrator:
    def __init__(
        self,
        memory_manager: Optional[MemoryManager] = None,
        agent_registry=None,
    ):
        self.memory = memory_manager or MemoryManager()

        # Shared ToolRegistry singleton — result cache is reused everywhere.
        self._tool_registry = ToolRegistry()

        # Inject the shared registry so context builder shares the same cache.
        self._context_builder = BaseContextBuilder(registry=self._tool_registry)
        self._astro_state_builder = AstrologicalStateBuilder()
        self._agent_registry = agent_registry

    @property
    def agent_registry(self):
        """Lazy-load dynamic AgentRegistry (auto-discovers all implementations)."""
        if self._agent_registry is None:
            self._agent_registry = _DynamicAgentRegistry()
        return self._agent_registry

    # Core pipeline

    async def _prepare_pipeline(self, request_context: RequestContext) -> Tuple[Any, str, Any]:
        """
        Standardises the initial pipeline setup for both sync and streaming flows.

        Returns: (agent, agent_id, context)
        Returns a plain dict when the request short-circuits (onboarding).
        """
        session_id = request_context.session_id
        user_input = request_context.user_input
        input_data = request_context.metadata

        # 1. Load conversation history (async)
        history = await self.memory.async_get_history(session_id)
        request_context.history = history

        # 2. Load Session State
        state_dict = await self.memory.async_get_session_state(session_id)
        if state_dict:
            session_state = SessionState(**state_dict)
        else:
            session_state = SessionState(session_id=session_id)

        request_context.session_state = session_state

        onboarding = OnboardingManager(session_state)

        # 3. Onboarding — extract entities, geocode, persist
        if not session_state.onboarding_completed:
            changed = onboarding.process_message(user_input)

            # Geocode birth_place as soon as it has been captured
            if session_state.birth_place and session_state.lat is None:
                await onboarding.geocode_and_save()
                changed = True

            if changed:
                await self.memory.async_set_session_state(session_id, session_state)

            if not session_state.onboarding_completed:
                return {"status": "onboarding", "response": onboarding.get_next_question(), "agent": None}

        # 4. Chart Generation Lifecycle
        t_chart = time.perf_counter()
        if session_state.onboarding_completed and not session_state.chart_generated:
            # Build chart_input with all available birth data, including geocoded coords
            chart_input = self._build_chart_input(session_state, input_data)
            context = await self.get_or_build_context(session_id, chart_input)
            session_state.chart_generated = True
            await self.memory.async_set_session_state(session_id, session_state)
            logger.info(
                "[Orchestrator] Full chart/context built in %.2fms",
                (time.perf_counter() - t_chart) * 1000,
            )
            # The last onboarding message (e.g. birth place) must NOT be passed
            # to the agent — the LLM would treat it as a query and re-ask for
            # birth data.  Return a transitional "chart ready" response instead.
            name = session_state.user_name or "ji"
            return {
                "status": "chart_ready",
                "response": (
                    f"Namaste {name}! Your cosmic blueprint is ready. "
                    "I have analysed your birth chart, active Dasha periods, and current transits. "
                    "You may now ask me anything — career, relationships, health, spirituality, or timing of events."
                ),
                "agent": None,
            }
        else:
            # Pass enriched input so lat/lon reach the builder if context ever needs rebuilding
            context = await self.get_or_build_context(
                session_id, self._build_chart_input(session_state, input_data)
            )
            logger.debug(
                "[Orchestrator] Existing context loaded in %.2fms",
                (time.perf_counter() - t_chart) * 1000,
            )

        if context is None:
            return {"status": "missing_data", "response": onboarding.get_next_question(), "agent": None}

        # 5. Resolve agent (async)
        t_agent = time.perf_counter()
        agent_id = await self._resolve_agent(session_id, user_input, request_context.agent_id)
        agent = self.agent_registry.get_agent(agent_id)
        logger.debug("[Orchestrator] Agent resolved in %.2fms", (time.perf_counter() - t_agent) * 1000)

        # 6. Populate RequestContext.base_context
        if isinstance(context, dict):
            request_context.base_context = context
        elif hasattr(context, "model_dump"):
            request_context.base_context = context.model_dump()
        else:
            request_context.base_context = context

        # 7. Build / reuse AstrologicalState
        #    When loaded from disk/Redis the state is a plain dict — re-hydrate it.
        existing_state = request_context.base_context.get("astrological_state")
        if existing_state:
            existing_state = self._coerce_astro_state(existing_state)
            request_context.astrological_state = existing_state
            logger.debug("[Orchestrator] Reusing existing AstrologicalState from context.")
        elif not request_context.astrological_state:
            t_state = time.perf_counter()
            # Make sure lat/lon from session_state reach the builder
            enriched_input = self._build_chart_input(session_state, input_data)
            request_context.astrological_state = self._build_astro_state(
                enriched_input, request_context.base_context
            )
            logger.info(
                "[Orchestrator] AstrologicalState built in %.2fms",
                (time.perf_counter() - t_state) * 1000,
            )

        return agent, agent_id, context

    # Request handlers

    async def handle_request(self, request_context: RequestContext) -> Dict[str, Any]:
        """
        Core request flow (async):
          history → context (load or prompt) → agent → response → save
        """
        try:
            logger.info(
                "[Orchestrator] Incoming request for session: %s", request_context.session_id
            )

            pipeline_res = await self._prepare_pipeline(request_context)

            # Short-circuit from onboarding
            if isinstance(pipeline_res, dict):
                return pipeline_res

            agent, agent_id, context = pipeline_res

            # Run the agent with a 30-second hard timeout
            response = await asyncio.wait_for(
                agent.run(request_context=request_context),
                timeout=30.0,
            )

            # Persist conversation turn (async)
            await self.memory.async_save_message(
                request_context.session_id, request_context.user_input, response, agent_id=agent_id
            )

            return {"status": "success", "response": response, "agent": agent_id}

        except ValueError as ve:
            return {"status": "missing_data", "response": str(ve), "agent": None}
        except asyncio.TimeoutError:
            raise asyncio.TimeoutError("The request to the astrologer agent timed out.")

    async def handle_request_stream(self, request_context: RequestContext):
        """
        Streaming request flow (async). Yields structured SSE events.
        """
        session_id = request_context.session_id
        user_input = request_context.user_input

        # Yield started event immediately
        yield {
            "event": "request_started",
            "data": {"session_id": session_id, "agent_id": request_context.agent_id or "auto"},
        }

        try:
            yield {"event": "astrological_state_loading", "data": {}}

            pipeline_res = await self._prepare_pipeline(request_context)

            if isinstance(pipeline_res, dict):
                yield {"event": "response_chunk", "data": {"content": pipeline_res.get("response", "")}}
                yield {"event": "completed", "data": pipeline_res}
                return

            agent, agent_id, context = pipeline_res

            # Emit dasha + transit summaries
            state = request_context.astrological_state
            if state and hasattr(state, "dasha"):
                yield {
                    "event": "dasha_analysis",
                    "data": {
                        "mahadasha": {
                            "planet": state.dasha.mahadasha.planet,
                            "start_date": state.dasha.mahadasha.start_date,
                            "end_date": state.dasha.mahadasha.end_date,
                            "remaining_days": state.dasha.mahadasha.remaining_days,
                        },
                        "antardasha": {
                            "planet": state.dasha.antardasha.planet if state.dasha.antardasha else None,
                            "start_date": state.dasha.antardasha.start_date if state.dasha.antardasha else None,
                            "end_date": state.dasha.antardasha.end_date if state.dasha.antardasha else None,
                            "remaining_days": state.dasha.antardasha.remaining_days if state.dasha.antardasha else None,
                        },
                    },
                }
                yield {
                    "event": "transit_analysis",
                    "data": {
                        "transits": [
                            {
                                "planet": t.planet,
                                "current_sign": t.current_sign,
                                "current_degree": t.current_degree,
                                "is_retrograde": t.is_retrograde,
                                "house_from_lagna": t.house_from_lagna,
                                "transit_type": t.transit_type,
                            }
                            for t in state.major_transits
                        ],
                        "active_house_triggers": state.active_house_triggers,
                        "active_planetary_activations": state.active_planetary_activations,
                    },
                }

            # Stream agent response
            full_response = ""
            stream_gen = agent.run_stream(request_context=request_context)
            while True:
                try:
                    event = await asyncio.wait_for(stream_gen.__anext__(), timeout=30.0)
                    yield event
                    if event.get("event") == "response_chunk":
                        full_response += event.get("data", {}).get("content", "")
                except StopAsyncIteration:
                    break

            if full_response:
                await self.memory.async_save_message(
                    session_id, user_input, full_response, agent_id=agent_id
                )

            yield {
                "event": "completed",
                "data": {"response": full_response, "session_id": session_id, "agent_id": agent_id},
            }

        except ValueError as ve:
            yield {"event": "error", "data": {"message": str(ve), "error_code": "MISSING_BIRTH_DETAILS"}}
        except asyncio.TimeoutError:
            yield {"event": "error", "data": {"message": "Request timed out.", "error_code": "TIMEOUT"}}
        except Exception as e:
            logger.error("[Orchestrator] Stream error: %s", e, exc_info=True)
            yield {"event": "error", "data": {"message": "An internal error occurred.", "error_code": "INTERNAL_ERROR"}}

    # Helpers

    def _build_chart_input(
        self, session_state: SessionState, fallback_input: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Merge SessionState birth fields with any extra metadata from the request.
        Ensures lat/lon (geocoded at onboarding) always reach the chart builders.
        """
        base = dict(fallback_input or {})
        base.update({
            "name":  session_state.user_name,
            "dob":   session_state.dob,
            "tob":   session_state.tob,
            "place": session_state.birth_place,
        })
        if session_state.lat is not None:
            base["lat"] = session_state.lat
        if session_state.lon is not None:
            base["lon"] = session_state.lon
        return base

    def _build_astro_state(
        self,
        input_data: Optional[Dict[str, Any]],
        base_context: Optional[Dict[str, Any]],
    ):
        """
        Build AstrologicalState from input_data + base_context.
        Returns None silently on failure — never breaks the main flow.
        """
        if not input_data or not input_data.get("dob"):
            return None
        try:
            state = self._astro_state_builder.build(
                input_data=input_data,
                base_context=base_context,
            )
            logger.info(
                "[Orchestrator] AstrologicalState ready: Maha=%s, Transits=%d",
                state.dasha.mahadasha.planet, len(state.major_transits),
            )
            return state
        except Exception as e:
            logger.error("[Orchestrator] AstrologicalState build failed — LLM will lack timing context: %s", e, exc_info=True)
            return None

    @staticmethod
    def _coerce_astro_state(raw):
        """
        Re-hydrate a plain dict (loaded from JSON storage) into an
        AstrologicalState Pydantic object so attribute access works correctly.
        Returns the original value if it is already an object or cannot be parsed.
        """
        if isinstance(raw, dict):
            try:
                from app.schemas.astrological_state import AstrologicalState
                return AstrologicalState(**raw)
            except (TypeError, ValueError, KeyError) as exc:
                logger.warning(
                    "[Orchestrator] Could not coerce astrological_state dict → object: %s", exc
                )
        return raw

    async def get_or_build_context(
        self,
        session_id: str,
        input_data: Optional[Dict[str, Any]],
    ) -> Optional[Dict[str, Any]]:
        """
        Return existing context (from Redis or file) or build + store a new one.
        Context is NEVER recomputed once stored for a session.
        A per-session asyncio.Lock ensures concurrent requests don't build twice.
        """
        # Fast-path: context already stored (no lock needed).
        existing = await self.memory.async_get_context(session_id)
        if existing is not None:
            return existing

        if not input_data:
            return None

        # Acquire per-session lock before building.
        if session_id not in _session_locks:
            lock = asyncio.Lock()
            _session_locks[session_id] = lock
        else:
            lock = _session_locks[session_id]

        async with lock:
            # Re-check under lock — another coroutine may have built it.
            existing = await self.memory.async_get_context(session_id)
            if existing is not None:
                return existing

            # 2. Build from scratch
            logger.info("[Orchestrator] Building BaseContext for session %s...", session_id)
            context = await self._context_builder.build(input_data)

            # 3. Inject AstrologicalState at build time (serialised as dict for storage)
            astro_state = self._build_astro_state(
                input_data,
                context.model_dump() if hasattr(context, "model_dump") else context,
            )
            if astro_state:
                context.astrological_state = (
                    astro_state.model_dump() if hasattr(astro_state, "model_dump") else astro_state
                )

            # 4. Persist — never rebuilds again for this session
            await self.memory.async_set_context(session_id, context)

        return await self.memory.async_get_context(session_id)  # returns dict form

    async def _resolve_agent(
        self, session_id: str, user_input: str, request_agent_id: Optional[str] = None
    ) -> str:
        """Return agent_id for this session (async — uses Redis for persistence)."""
        if request_agent_id:
            logger.info("[Orchestrator] Using request-level agent_id: %s", request_agent_id)
            await self.memory.async_set_agent(session_id, request_agent_id)
            return request_agent_id

        explicit_request = self._check_explicit_switch(user_input)
        if explicit_request:
            logger.info("[Orchestrator] Explicit agent switch: %s", explicit_request)
            await self.memory.async_set_agent(session_id, explicit_request)
            return explicit_request

        existing = await self.memory.async_get_agent(session_id)
        if existing:
            return existing

        agent_id = self._route_intent(user_input)
        await self.memory.async_set_agent(session_id, agent_id)
        return agent_id

    def _check_explicit_switch(self, user_input: str) -> Optional[str]:
        query = user_input.lower()
        if any(kw in query for kw in ("switch to", "talk to", "change to")):
            if "priya" in query:                        return "dr-priya"
            if "sunita" in query:                       return "sunita-mishra"
            if "guruji" in query or "aditya" in query: return "guruji-aditya"
            if "yuvraj" in query:                       return "yuvraj-singh"
            if "ramesh" in query:                       return "pandit-ramesh"
        return None

    _INTENT_MAP: Dict[str, List[str]] = {
        "dr-priya":      ["career", "job", "work", "business", "finance", "salary", "promotion", "profession"],
        "sunita-mishra": ["marriage", "wedding", "spouse", "love", "relationship", "partner", "divorce", "compatibility"],
        "guruji-aditya": ["spiritual", "karma", "moksha", "dharma", "past life", "soul", "meditation", "liberation"],
        "yuvraj-singh":  ["modern", "startup", "social", "instagram", "digital", "tech", "entrepreneur", "online"],
        "pandit-ramesh": ["lagna", "nakshatra", "dasha", "transit", "yoga", "panchang", "kundali", "horoscope"],
    }

    def _route_intent(self, user_input: str) -> str:
        """Score all agents by keyword hits; pick the highest. Ties → pandit-ramesh."""
        q = user_input.lower()
        scores = {
            agent_id: sum(1 for kw in kws if kw in q)
            for agent_id, kws in self._INTENT_MAP.items()
        }
        best_agent = max(scores, key=scores.get)
        if scores[best_agent] > 0:
            return best_agent
        return "pandit-ramesh"  # default: general Vedic astrologer
