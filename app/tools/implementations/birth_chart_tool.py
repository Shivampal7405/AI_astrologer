"""
app/tools/implementations/birth_chart_tool.py
Computes natal Kundali — planetary positions, houses, ascendant.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from app.tools.base_tool import BaseTool, ToolMetadata
from app.tools import astro_wrappers


class BirthChartTool(BaseTool):
    """Birth chart computation — deterministic, LLM-free."""

    METADATA = ToolMetadata(
        name="birth_chart",
        description=(
            "Generates the complete natal Kundali: all 10 planetary positions "
            "(including Lagna, Rahu, Ketu), house placements, Nakshatra, and "
            "Nakshatra Pada using the Lahiri ayanamsha via Swiss Ephemeris."
        ),
        domains=["birth_chart", "natal", "lagna", "planetary_positions"],
        capabilities=["planets", "houses", "ascendant", "nakshatra"],
        requires_chart=True,
    )

    async def execute(self, input_data: Dict[str, Any], context: Optional[Any] = None) -> Dict[str, Any]:
        try:
            data = astro_wrappers.get_birth_chart(input_data, context)
            return self.success(data)
        except Exception as exc:
            return self.error(str(exc))
