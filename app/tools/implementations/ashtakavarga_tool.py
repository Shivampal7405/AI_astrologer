"""
app/tools/implementations/ashtakavarga_tool.py
Computes Ashtakavarga scores — Sarvashtakavarga and Bhinnastakavarga.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from app.tools.base_tool import BaseTool, ToolMetadata
from app.tools import astro_wrappers


class AshtakavargaTool(BaseTool):
    """Ashtakavarga strength scoring for all 7 classical planets."""

    METADATA = ToolMetadata(
        name="ashtakavarga",
        description=(
            "Calculates Ashtakavarga (8-source) scores for each of the 7 classical "
            "planets (Sun through Saturn) plus Sarvashtakavarga (combined) totals. "
            "Scores indicate a planet's relative strength in each sign/house."
        ),
        domains=["ashtakavarga", "strength", "transit_strength", "yoga"],
        capabilities=["sarvashtakavarga", "planet_scores", "house_strength"],
        requires_chart=True,
    )

    async def execute(self, input_data: Dict[str, Any], context: Optional[Any] = None) -> Dict[str, Any]:
        try:
            data = astro_wrappers.get_ashtakavarga(input_data, context)
            if data.get("status") == "success":
                return self.success({"scores": data.get("scores", {})})
            return self.error(data.get("message", "Ashtakavarga computation failed"))
        except Exception as exc:
            return self.error(str(exc))
