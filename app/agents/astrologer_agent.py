"""
AstrologerAgent — Concrete agent backed by a Gemini/LLM call.

Reads its persona + reasoning_framework from astrologers_config.py.
Primary path: delegates to AgentExecutor (Plan → Reason → Act loop).
Fallback path: _build_prompt() for direct/lightweight calls.
"""

import json
from typing import Dict, Any, List
from app.agents.base_agent import BaseAgent
from app.config.astrologers_config import get_astrologer


class AstrologerAgent(BaseAgent):
    """
    A concrete astrologer agent.

    run() delegates to AgentExecutor which runs the full
    Plan → Reason → (optional Tool) → Persona Response loop.

    _build_prompt() remains available as the direct fallback
    (used by AgentExecutor's _generate_response step).
    """

    def __init__(self, agent_id: str):
        config = get_astrologer(agent_id)
        if not config:
            raise ValueError(f"Unknown agent ID: {agent_id}")
        super().__init__(config)







    async def _build_prompt(
        self,
        user_input: str,
        lensed_context: Dict[str, Any],
        history: List[Dict]
    ) -> str:
        """
        Assembles a direct LLM prompt.
        Used as the fallback when AgentExecutor calls _generate_response.
        Still passes FULL BaseContext + reasoning lens (no data hidden).
        """
        lens     = lensed_context.get("reasoning_lens", {})
        full_ctx = lensed_context.get("full_context", {})

        lens_instruction = (
            f"You are analyzing this chart as {lens.get('agent_name')}, "
            f"a specialist in [{lens.get('primary_focus')}].\n\n"
            f"REASONING PRIORITY (apply in this order): "
            f"{' → '.join(lens.get('reasoning_order', []))}.\n\n"
            f"Give PRIMARY attention to:\n"
            f"  • Houses: {lens.get('priority_houses')}\n"
            f"  • Planets: {lens.get('priority_planets')}\n\n"
            f"CONFIDENCE WEIGHTING RULES:\n"
            f"  • Assign HIGHER confidence when priority houses and planets\n"
            f"    consistently reinforce the same conclusion.\n"
            f"  • Assign LOWER confidence (and say so explicitly) when signals\n"
            f"    conflict — e.g. strong 10th house BUT afflicted Saturn, or\n"
            f"    favorable Dasha BUT difficult transit. Do not paper over\n"
            f"    contradictions; surface them as nuanced guidance.\n"
            f"  • Use language like: 'strong indications', 'moderate likelihood',\n"
            f"    'mixed signals — proceed with caution', 'significant uncertainty'.\n\n"
            f"IMPORTANT: Do NOT ignore other chart elements if they strongly "
            f"influence the result. Your domain expertise shapes your PERSPECTIVE, "
            f"not your data access. A 8th house affliction must be mentioned even "
            f"in a career reading if it introduces real risk."
        )

        chart_json = json.dumps(full_ctx, ensure_ascii=False, indent=2)

        history_block = ""
        if history:
            lines = []
            for turn in history[-6:]:
                lines.append(f"User: {turn.get('user', '')}")
                lines.append(f"Agent: {turn.get('agent', '')}")
            history_block = "\n\nCONVERSATION HISTORY:\n" + "\n".join(lines)

        full_prompt = (
            f"{self.system_prompt}\n\n"
            f"{'=' * 60}\n"
            f"REASONING LENS\n"
            f"{'=' * 60}\n"
            f"{lens_instruction}\n\n"
            f"{'=' * 60}\n"
            f"COMPLETE KUNDALI DATA\n"
            f"{'=' * 60}\n"
            f"{chart_json}"
            f"{history_block}\n\n"
            f"{'=' * 60}\n"
            f"USER QUERY\n"
            f"{'=' * 60}\n"
            f"{user_input}"
        )

        from app.llm.interpreter import generate_interpretation
        return await generate_interpretation(
            prompt=full_prompt,
            system_prompt=self.system_prompt,
            lang=full_ctx.get("meta", {}).get("lang", "en"),
        )


