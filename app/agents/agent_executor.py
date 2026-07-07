"""
AgentExecutor — the Plan → Reason → Act orchestration loop.

This is the core intelligence loop for each agent turn.
It coordinates:
  1. Planner  → decides WHAT to do
  2. Reasoner → computes HOW to interpret the chart
  3. ToolRegistry (optional) → runs ONE live tool if required
  4. Persona prompt → applies agent voice to the final response

Design rules:
  - Max ONE tool call per cycle (prevents runaway loops)
  - Determinism preserved: tools via ToolRegistry only
  - LLM is the interpretation layer, never the computation layer
  - If planner says "ask", return clarification immediately — no LLM call
"""

import asyncio
import time
import logging
from typing import Dict, Any, Optional
from app.agents.planner import Planner
from app.agents.reasoner import Reasoner
from app.schemas.request_context import RequestContext
from app.tools.registry import ToolRegistry     # dynamic registry (auto-discovers tools)
from app.memory import (
    MemoryExtractor,
    LongTermMemoryStore,
    MemoryContextBuilder,
    MemoryContext
)
import app.db.storage as db_storage

logger = logging.getLogger("kundali.observability")


class AgentExecutor:
    """
    Orchestrates the Plan → Reason → Act loop for a single agent turn.
    One instance is shared across agents (stateless per call).
    """

    _MAX_TOOL_CALLS = 1   # Hard limit per cycle — prevents infinite loops

    def __init__(self, use_llm_planner: bool = False, llm=None):
        self.planner         = Planner(use_llm=use_llm_planner, llm=llm)
        self.reasoner        = Reasoner()
        self.registry        = ToolRegistry()
        self.extractor       = MemoryExtractor()
        self.ltm_store       = LongTermMemoryStore()
        self.mem_ctx_builder = MemoryContextBuilder(ltm_store=self.ltm_store)

    async def run(
        self,
        agent,                        # BaseAgent instance
        request_context: RequestContext,
    ) -> str:
        """
        Execute one full Plan → Reason → Act cycle (ASYNCHRONOUS).
        """
        start_time = time.perf_counter()
        trace = request_context.trace
        history = request_context.history or []
        user_input = request_context.user_input
        context_dict = request_context.base_context
        tool_calls = 0
        context_meta = context_dict.get("meta", {}) if context_dict else None

        mem_ctx: MemoryContext = self.mem_ctx_builder.build(
            session_id=request_context.session_id,
            session_state=request_context.session_state,
            astro_state=request_context.astrological_state,
            chart_context=request_context.base_context,
        )
        request_context.set_temp_data("memory_context", mem_ctx)

        plan_start = time.perf_counter()
        plan = await self.planner.plan(request_context)
        if trace:
            trace.planner_decision = plan
            trace.add_timing("planner", round((time.perf_counter() - plan_start) * 1000))

        if plan["action"] == "ask_clarification":
            response = self._ask_for_data(agent, plan["reason"])
            self._log_observability(request_context, agent.name, plan, start_time)
            return response

        tool_result: Optional[Dict] = None
        if plan["action"] == "use_tool" and plan["tool"] != "none" and tool_calls < self._MAX_TOOL_CALLS:
            tool_start = time.perf_counter()
            tool_name = plan["tool"]
            try:
                registry_response = await self.registry.execute_async(tool_name, context_meta)
                tool_calls += 1
                if registry_response.get("status") == "success":
                    tool_result = registry_response.get("data", {})
                else:
                    tool_result = {"error": registry_response.get("message", "Tool error")}
            except Exception as e:
                tool_result = {"error": str(e)}
            
            if trace:
                trace.add_timing("tool", round((time.perf_counter() - tool_start) * 1000))

        request_context.set_temp_data("tool_result", tool_result)

        reasoning_start = time.perf_counter()
        reasoning = await agent.reason(request_context, plan)
        if trace:
            trace.add_timing("reasoner", round((time.perf_counter() - reasoning_start) * 1000))

        response = await self._generate_response(
            agent=agent,
            request_context=request_context,
            user_input=user_input,
            lensed_context=reasoning.get("lensed_context", {}),
            reasoning=reasoning,
            plan=plan,
            tool_result=tool_result,
            history=history
        )
        self._log_observability(request_context, agent.name, plan, start_time)
        asyncio.create_task(self._background_tasks(request_context, agent, response))

        return response

    async def run_stream(self, agent, request_context: RequestContext):
        """
        Execute one full Plan → Reason → Act cycle as an async generator.
        Yields structured event dicts.
        """
        start_time = time.perf_counter()
        trace = request_context.trace
        history = request_context.history or []
        user_input = request_context.user_input
        context_dict = request_context.base_context
        tool_calls = 0
        context_meta = context_dict.get("meta", {}) if context_dict else None

        mem_ctx: MemoryContext = self.mem_ctx_builder.build(
            session_id=request_context.session_id,
            session_state=request_context.session_state,
            astro_state=request_context.astrological_state,
            chart_context=request_context.base_context,
        )
        request_context.set_temp_data("memory_context", mem_ctx)

        yield {"event": "planner_started", "data": {}}
        plan = await self.planner.plan(request_context)
        if trace:
            trace.planner_decision = plan

        if plan["action"] == "ask_clarification":
            response = self._ask_for_data(agent, plan["reason"])
            yield {"event": "response_chunk", "data": {"content": response}}
            return

        tool_result: Optional[Dict] = None
        if plan["action"] == "use_tool" and plan["tool"] != "none" and tool_calls < self._MAX_TOOL_CALLS:
            yield {"event": "tool_started", "data": {"tool": plan["tool"]}}
            registry_response = await self.registry.execute_async(plan["tool"], context_meta)
            tool_calls += 1
            if registry_response.get("status") == "success":
                tool_result = registry_response.get("data", {})
            else:
                tool_result = {"error": registry_response.get("message", "Tool error")}

        request_context.set_temp_data("tool_result", tool_result)

        yield {"event": "reasoning_started", "data": {"agent": agent.name}}
        reasoning = await agent.reason(request_context, plan)

        full_response = ""
        async for chunk in self._generate_response_stream(
            agent=agent,
            request_context=request_context,
            user_input=user_input,
            lensed_context=reasoning.get("lensed_context", {}),
            reasoning=reasoning,
            plan=plan,
            tool_result=tool_result,
            history=history
        ):
            full_response += chunk
            yield {"event": "response_chunk", "data": {"content": chunk}}

        self._log_observability(request_context, agent.name, plan, start_time)

        if full_response:
            asyncio.create_task(self._background_tasks(request_context, agent, full_response))

    # Private Helpers (Async)

    async def _generate_response(self, **kwargs) -> str:
        """Execute request via final formatter and LLM."""
        from app.memory import format_as_messages
        from app.llm.interpreter import generate_from_messages
        
        mem_ctx = kwargs["request_context"].get_temp_data("memory_context")
        
        messages = format_as_messages(
            system_prompt = kwargs["agent"].system_prompt,
            mem_ctx       = mem_ctx,
            reasoning     = kwargs["reasoning"],
            tool_result   = kwargs["tool_result"],
            user_input    = kwargs["user_input"]
        )
        
        return await generate_from_messages(messages=messages)

    async def _generate_response_stream(self, **kwargs):
        """Execute streaming request via final formatter and LLM."""
        from app.memory import format_as_messages
        from app.llm.interpreter import generate_from_messages_stream
        
        mem_ctx = kwargs["request_context"].get_temp_data("memory_context")
        
        messages = format_as_messages(
            system_prompt = kwargs["agent"].system_prompt,
            mem_ctx       = mem_ctx,
            reasoning     = kwargs["reasoning"],
            tool_result   = kwargs["tool_result"],
            user_input    = kwargs["user_input"]
        )
        
        async for chunk in generate_from_messages_stream(messages=messages):
            yield chunk

    def _ask_for_data(self, agent, reason: str) -> str:
        """Format a clarification request when information is missing."""
        return f"{agent.name}: I need a bit more information to help you accurately. {reason}"

    async def _background_tasks(self, request_context, agent, response):
        """Handle memory extraction in a thread so CPU work doesn't block the event loop."""
        try:
            profile = await asyncio.to_thread(
                self._sync_memory_update,
                request_context.session_id,
                request_context.user_input,
                response,
                agent.agent_id,
            )
            await db_storage.save_memory_profile(request_context.session_id, profile)
        except Exception as exc:
            logger.warning(
                "[BackgroundTask] Memory extraction failed for session=%s: %s",
                request_context.session_id, exc, exc_info=True,
            )

    def _sync_memory_update(self, session_id: str, user_input: str, response: str, agent_id: str):
        profile = self.ltm_store.load(session_id)
        self.extractor.extract_and_update(profile, user_input, response, agent_id)
        self.ltm_store.cache_update(profile)  # warm in-memory cache; DB handles persistence
        return profile

    def _log_observability(self, request_context: RequestContext, agent_name: str, plan: Dict[str, Any], start_time: float):
        """Log runtime execution metrics for observability and auditing."""
        duration_ms = round((time.perf_counter() - start_time) * 1000)
        logger.info(
            f"[Observability] Session: {request_context.session_id} | Agent: {agent_name} | "
            f"Action: {plan.get('action')} | Tool: {plan.get('tool')} | Duration: {duration_ms}ms"
        )
        if request_context.trace:
            request_context.trace.add_timing("total", duration_ms)
