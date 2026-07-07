"""
app/agents/base_agent.py — Abstract base class for all astrologer agents.

Design principles:
  ❌ No agent-specific astrology logic here.
  ❌ No hardcoded persona prompts here.
  ✅ One standardized interface every agent MUST implement.
  ✅ plan / reason / respond lifecycle defined at this layer.
  ✅ Metadata fully typed — registry uses it for discovery + API.

Rule: Adding a new agent = create file, inherit BaseAgent, register. DONE.
"""

from __future__ import annotations

from abc import ABC
from typing import Any, Dict, List, Optional

from app.schemas.request_context import RequestContext


class AgentCapability:
    """Named constants for agent capability tags."""
    BIRTH_CHART      = "birth_chart"
    DASHA_ANALYSIS   = "dasha_analysis"
    TRANSIT_ANALYSIS = "transit_analysis"
    ASPECT_ANALYSIS  = "aspect_analysis"
    PANCHANG         = "panchang"
    ASHTAKAVARGA     = "ashtakavarga"
    REMEDY           = "remedy"
    MARRIAGE_COMPAT  = "marriage_compatibility"
    SPIRITUAL        = "spiritual"
    CAREER           = "career"
    FAMILY           = "family"
    MODERN           = "modern"


class AgentMetadata:
    """
    Immutable metadata record for an agent.
    Used by AgentRegistry to surface agent information without instantiating
    the concrete class, and by the /api/v1/agents endpoint.
    """

    __slots__ = (
        "agent_id",
        "name",
        "description",
        "expertise_domains",
        "primary_focus",
        "reasoning_style",
        "capabilities",
        "communication_style",
        "language",
    )

    def __init__(
        self,
        agent_id: str,
        name: str,
        description: str,
        expertise_domains: List[str],
        primary_focus: str,
        reasoning_style: str,
        capabilities: List[str],
        communication_style: str,
        language: str = "hi",
    ) -> None:
        self.agent_id          = agent_id
        self.name              = name
        self.description       = description
        self.expertise_domains = expertise_domains
        self.primary_focus     = primary_focus
        self.reasoning_style   = reasoning_style
        self.capabilities      = capabilities
        self.communication_style = communication_style
        self.language          = language

    def to_dict(self) -> Dict[str, Any]:
        """Public-safe dict — never exposes prompts or internal logic."""
        return {
            "id":                 self.agent_id,
            "name":               self.name,
            "description":        self.description,
            "expertise_domains":  self.expertise_domains,
            "primary_focus":      self.primary_focus,
            "reasoning_style":    self.reasoning_style,
            "capabilities":       self.capabilities,
            "communication_style": self.communication_style,
            "language":           self.language,
        }


class BaseAgent(ABC):
    """
    Abstract base class — every astrologer agent MUST inherit this.

    Lifecycle
    ---------
    plan()    → decide which tools / reasoning path to use
    reason()  → interpret chart data through agent's expertise lens
    respond() → format + return the final response string

    The default implementations of plan/reason/respond are stubs.
    Concrete agents override what they need; the executor calls run().

    Core rule:
      ALL agents receive the SAME BaseContext + AstrologicalState.
      Agents differ ONLY in reasoning lens and communication style.
      No agent is allowed to invent or override chart facts.
    """

    # ------------------------------------------------------------------ #
    #  METADATA — every concrete agent MUST define this class attribute   #
    # ------------------------------------------------------------------ #
    METADATA: AgentMetadata  # Must be set in each implementation class

    # ------------------------------------------------------------------ #
    #  IDENTITY (populated from config in __init__)                       #
    # ------------------------------------------------------------------ #
    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        """
        Base constructor. If config is missing (common in registry discovery),
        it attempts to load from app.config.astrologers_config, then falls back to class-level METADATA.
        """
        self._executor = None
        meta = getattr(self.__class__, "METADATA", None)
        if config is None and meta and meta.agent_id:
            try:
                from app.config.astrologers_config import get_astrologer
                config = get_astrologer(meta.agent_id)
            except ImportError:
                config = None
        self.config = config or {}
        self.agent_id: str = self.config.get("id") or (meta.agent_id if meta else "unknown")
        self.name: str = self.config.get("name") or (meta.name if meta else "Unknown Agent")
        self.system_prompt: str = self.config.get("system_prompt", "")
        self.communication_style: str = self.config.get("communication_style") or (meta.communication_style if meta else "Professional.")

        expertise = self.config.get("expertise", {})
        self.domains: List[str] = expertise.get("domains") or (meta.expertise_domains if meta else [])
        self.primary_focus: str = expertise.get("primary_focus") or (meta.primary_focus if meta else "general")

        framework = self.config.get("reasoning_framework", {})
        self.priority_order: List[str] = framework.get(
            "priority_order", ["house", "house_lord", "dasha", "transit"]
        )
        self.focus_houses: List[int] = framework.get("focus_houses", list(range(1, 13)))
        self.focus_planets: List[str] = framework.get(
            "focus_planets",
            ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"],
        )

    @property
    def executor(self):
        """Lazy-loaded AgentExecutor."""
        if self._executor is None:
            from app.agents.agent_executor import AgentExecutor
            self._executor = AgentExecutor()
        return self._executor

    # ------------------------------------------------------------------ #
    #  ABSTRACT CONTRACT                                                  #
    # ------------------------------------------------------------------ #

    async def reason(
        self,
        request_context: RequestContext,
        plan: Dict[str, Any],
    ) -> Dict[str, Any]:
        lensed = self._apply_reasoning_lens(request_context.base_context)
        lens = lensed["reasoning_lens"]
        tool_result = request_context.get_temp_data("tool_result")
        analysis = await self.executor.reasoner.reason(request_context, lens, plan, tool_result)
        analysis["lensed_context"] = lensed
        return analysis

    # ------------------------------------------------------------------ #
    #  LIFECYCLE METHODS                                                  #
    # ------------------------------------------------------------------ #

    async def plan(self, request_context: RequestContext) -> Dict[str, Any]:
        """
        Decision phase. Default uses centralized Planner.
        Override for agent-specific tool selection.
        """
        return await self.executor.planner.plan(request_context)

    async def respond(
        self,
        request_context: RequestContext,
        reasoning: Dict[str, Any],
    ) -> str:
        """
        Format + return the final response string.
        """
        # Delegate to executor for unified prompt assembly and LLM call
        return await self.executor._generate_response(
            agent=self,
            request_context=request_context,
            user_input=request_context.user_input,
            lensed_context=reasoning.get("lensed_context", self._apply_reasoning_lens(request_context.base_context)),
            reasoning=reasoning,
            plan={},
            tool_result=request_context.get_temp_data("tool_result"),
            history=request_context.history or []
        )

    # ------------------------------------------------------------------ #
    #  PRIMARY ENTRY POINT (called by Orchestrator)                      #
    # ------------------------------------------------------------------ #

    async def run(self, request_context: RequestContext) -> str:
        """
        Asynchronous entry point. 
        Full lifecycle: Plan -> Reason -> Respond.
        """
        return await self.executor.run(agent=self, request_context=request_context)

    async def run_stream(self, request_context: RequestContext):
        """
        Streaming entry point — yields SSE events.
        """
        async for event in self.executor.run_stream(agent=self, request_context=request_context):
            yield event

    # ------------------------------------------------------------------ #
    #  REASONING LENS (shared across all agents)                         #
    # ------------------------------------------------------------------ #

    def _apply_reasoning_lens(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Builds a ReasoningLens from this agent's config and packages it with
        the FULL BaseContext.

        Immutable rule: every agent sees the COMPLETE chart.
        Only attention priority differs, never data access.
        """
        from app.schemas.reasoning_lens import (
            ReasoningLens, DOMAIN_PRIMARY_HOUSES, DOMAIN_PRIMARY_PLANETS
        )

        primary_houses = self.focus_houses or DOMAIN_PRIMARY_HOUSES.get(self.primary_focus, list(range(1, 13)))
        primary_planets = self.focus_planets or DOMAIN_PRIMARY_PLANETS.get(self.primary_focus, [
            "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"
        ])

        lens = ReasoningLens(
            domain=self.primary_focus,
            primary_houses=primary_houses,
            primary_planets=primary_planets,
            reasoning_order=self.priority_order,
        )

        return {
            "full_context": {
                "meta":         context.get("meta", {}),
                "birth_chart":  context.get("birth_chart"),
                "dashas":       context.get("dashas"),
                "aspects":      context.get("aspects"),
                "ashtakavarga": context.get("ashtakavarga"),
                "panchang":     context.get("panchang"),
                "transits":     context.get("transits"),
                "strength":     context.get("strength"),
            },
            "reasoning_lens": lens,
        }

    # ------------------------------------------------------------------ #
    #  UTILITY                                                            #
    # ------------------------------------------------------------------ #

    def get_metadata(self) -> AgentMetadata:
        """Return this agent's metadata record (used by registry + API)."""
        if hasattr(self.__class__, "METADATA"):
            return self.__class__.METADATA
        # Fallback: build from config
        return AgentMetadata(
            agent_id=self.agent_id,
            name=self.name,
            description=self.config.get("description", ""),
            expertise_domains=self.domains,
            primary_focus=self.primary_focus,
            reasoning_style=self.communication_style,
            capabilities=[],
            communication_style=self.communication_style,
        )

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} id={self.agent_id!r}>"
