"""
app/tools/implementations/aspects_tool.py
Computes planetary aspects (Drishti) — Vedic full and partial aspects.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from app.tools.base_tool import BaseTool, ToolMetadata
from app.tools import astro_wrappers


class AspectsTool(BaseTool):
    """Planetary aspect (Drishti) computation — full and special aspects."""

    METADATA = ToolMetadata(
        name="aspects",
        description=(
            "Calculates all Vedic planetary aspects (Drishti) for the natal chart. "
            "Includes full aspects (7th house), Mars special aspects (4th, 8th), "
            "Jupiter special aspects (5th, 9th), and Saturn special aspects (3rd, 10th)."
        ),
        domains=["aspects", "drishti", "planetary_influence", "yoga"],
        capabilities=["full_aspects", "special_aspects", "aspect_matrix"],
        requires_chart=True,
    )

    async def execute(self, input_data: Dict[str, Any], context: Optional[Any] = None) -> Dict[str, Any]:
        try:
            data = astro_wrappers.get_aspects(input_data, context)
            # get_aspects already returns {status, aspects/message} — normalize
            if data.get("status") == "success":
                return self.success({"aspects": data.get("aspects", [])})
            return self.error(data.get("message", "Aspect computation failed"))
        except Exception as exc:
            return self.error(str(exc))
