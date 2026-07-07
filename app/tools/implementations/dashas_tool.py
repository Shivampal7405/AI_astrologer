"""
app/tools/implementations/dashas_tool.py
Computes Vimshottari Dasha timeline — current, past, and future periods.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from app.tools.base_tool import BaseTool, ToolMetadata
from app.tools import astro_wrappers


class DashasTool(BaseTool):
    """Vimshottari Dasha computation — mahadasha, antardasha, sub-periods."""

    METADATA = ToolMetadata(
        name="dashas",
        description=(
            "Calculates the complete Vimshottari Dasha (120-year) timeline based on "
            "natal Moon longitude. Returns all mahadashas with start/end dates, "
            "identifies the current mahadasha and birth mahadasha."
        ),
        domains=["dasha", "timing", "prediction", "vimshottari"],
        capabilities=["mahadasha", "antardasha", "current_dasha", "dasha_timeline"],
        requires_chart=True,
    )

    async def execute(self, input_data: Dict[str, Any], context: Optional[Any] = None) -> Dict[str, Any]:
        try:
            data = astro_wrappers.get_dashas(input_data, context)
            return self.success(data)
        except Exception as exc:
            return self.error(str(exc))
