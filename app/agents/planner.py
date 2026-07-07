"""
Planner — decides WHAT the agent should do next.

Answers ONE question per cycle:
  "Given the user input and current context state,
   what is the best next action?"

Output is a structured plan dict — never free-form text.
The planner uses a small, deterministic LLM call via LangChain.

Design rules:
  - If birth details are missing  → action = "ask"
  - If context already has data   → prefer action = "answer"
  - Only request a tool if the query genuinely needs live data
    (e.g. current transits, today's panchang)
  - Max one tool decision per cycle (prevents runaway loops)
"""

import json
import logging
from typing import Dict, Any, List, Optional
from app.schemas.request_context import RequestContext
from app.schemas.planner_schema import PlannerOutput

logger = logging.getLogger("kundali.planner")


_INTENT_KEYWORDS: Dict[str, List[str]] = {
    "career":    ["career", "job", "work", "business", "promotion", "profession", "money", "finance"],
    "marriage":  ["marriage", "wedding", "spouse", "partner", "relationship", "love", "divorce"],
    "spiritual": ["spiritual", "karma", "moksha", "dharma", "meditation", "past life", "soul"],
    "health":    ["health", "illness", "disease", "body", "recovery", "medical"],
    "timing":    ["when", "how long", "how many years", "predict", "future", "timeline", "coming year"],
    "general":   [],   # fallback
}

_TOOL_KEYWORDS: Dict[str, List[str]] = {
    "transits":  ["transit", "current planet", "right now", "today", "this week", "this month", "timing"],
    "panchang":  ["panchang", "tithi", "nakshatra today", "muhurta", "auspicious", "lucky day"],
    "dashas":    ["dasha", "mahadasha", "antardasha", "period", "phase", "running dasha"],
}


class Planner:
    """
    Lightweight planning layer.
    Uses rule-based keyword matching as the primary fast path,
    with an optional LangChain LLM call for ambiguous cases.
    """

    def __init__(self, use_llm: bool = False, llm=None):
        """
        Args:
            use_llm: If True, fall through to LangChain for ambiguous queries.
            llm:     A LangChain BaseLLM/ChatModel instance (optional).
        """
        self.use_llm = use_llm
        self.llm = llm

    async def plan(
        self,
        request_context: RequestContext,
    ) -> Dict[str, Any]:
        """
        Decide the next action, returning a strictly validated plan.
        """
        user_input = request_context.user_input
        context_dict = request_context.base_context or {}
        context_available = bool(context_dict)
        meta = context_dict.get("meta")

        query = user_input.lower().strip()

        logger.debug("[Planner] context_exists = %s", context_available)
        
        if not (context_available and meta) or not self._has_required_meta(meta):
            plan_data = {
                "intent": "general",
                "action": "ask_clarification",
                "tool":   "none",
                "reason": "Birth details (DOB, TOB, place) are required before analysis."
            }
            return PlannerOutput(**plan_data).model_dump()

        # --- 2. Classify intent ---
        intent = self._classify_intent(query)

        # --- 3. Check if a live tool call is genuinely needed ---
        tool = self._decide_tool(query)

        # --- 4. Timing-aware classification using AstrologicalState ---
        astro_state = request_context.astrological_state
        timing_context = ""
        if astro_state:
            maha = astro_state.dasha.mahadasha.planet
            antar = astro_state.dasha.antardasha.planet if astro_state.dasha.antardasha else "N/A"
            transit_summary = ", ".join(
                f"{t.planet} in {t.current_sign} (H{t.house_from_lagna})"
                for t in astro_state.major_transits[:3]
            ) or "none computed"
            timing_context = (
                f"[AstroState] Current: {astro_state.current_date} | "
                f"Maha: {maha} | Antar: {antar} | Transits: {transit_summary}"
            )
            logger.debug("[Planner] %s", timing_context)

            # Auto-detect timing-sensitive queries even without keywords
            if intent == "general" and any(kw in query for kw in ["when", "how long", "predict", "future", "year", "coming"]):
                intent = "timing"

        # --- 5. If LLM enabled and query is ambiguous, refine via LangChain ---
        if self.use_llm and self.llm and tool == "none" and intent == "general":
            return await self._llm_plan(user_input, context_available)

        action = "use_tool" if tool != "none" else "answer"
        logger.info("[Planner] Classified Intent: %s | Action: %s | Tool: %s", intent, action, tool)

        plan_data = {
            "intent": intent,
            "action": action,
            "tool":   tool,
            "reason": self._build_reason(intent, action, tool)
        }
        return PlannerOutput(**plan_data).model_dump()


    def _has_required_meta(self, meta: Optional[Dict]) -> bool:
        """Ensure DOB, TOB, lat, lon are present and non-empty."""
        if not meta:
            return False
        return all([
            meta.get("dob"),
            meta.get("tob"),
            meta.get("lat") is not None,
            meta.get("lon") is not None,
        ])

    def _classify_intent(self, query: str) -> str:
        for intent, keywords in _INTENT_KEYWORDS.items():
            if any(kw in query for kw in keywords):
                return intent
        return "general"

    def _decide_tool(self, query: str) -> str:
        for tool, keywords in _TOOL_KEYWORDS.items():
            if any(kw in query for kw in keywords):
                return tool
        return "none"

    def _build_reason(self, intent: str, action: str, tool: str) -> str:
        if action == "ask_clarification":
            return "Missing birth details — must gather before analysis."
        if action == "use_tool":
            return f"Query requires live {tool} data not present in BaseContext."
        return f"BaseContext contains sufficient data to answer a {intent} query."

    async def _llm_plan(self, user_input: str, context_available: bool) -> Dict[str, Any]:
        """
        Fallback: ask the LLM to classify intent + action.
        Output is forced into the standard plan schema via JSON parsing.
        """
        prompt = (
            "You are a planning assistant for a Vedic astrology system.\n"
            "Given the user's query, output ONLY valid JSON with these fields:\n"
            '  "intent":  one of ["career","marriage","spiritual","health","general"]\n'
            '  "action":  one of ["ask_clarification","answer","use_tool"]\n'
            '  "tool":    one of ["dashas","transits","panchang","none"]\n'
            '  "reason":  one short sentence explaining why\n\n'
            f"Context available: {context_available}\n"
            f"User query: {user_input}\n\n"
            "JSON:"
        )
        try:
            # Check for async support in LangChain model
            if hasattr(self.llm, "apredict"):
                raw = await self.llm.apredict(prompt)
            else:
                # Fallback to sync in a thread pool or just sync if not available
                raw = self.llm.predict(prompt)
                
            import re
            # Extract first JSON object from response
            match = re.search(r"\{.*?\}", raw, re.DOTALL)
            if match:
                parsed = json.loads(match.group())
                return PlannerOutput(**parsed).model_dump()
        except Exception as e:
            logger.warning("[Planner] LLM fallback failed: %s", e)

        # Safe default
        return PlannerOutput(**{
            "intent": "general",
            "action": "answer",
            "tool":   "none",
            "reason": "Defaulting to answer — LLM plan unavailable."
        }).model_dump()
