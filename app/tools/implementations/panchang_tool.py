"""
app/tools/implementations/panchang_tool.py
Computes daily Panchang — Tithi, Nakshatra, Yoga, Karana, muhurtas.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from app.tools.base_tool import BaseTool, ToolMetadata
from app.tools import astro_wrappers


class PanchangTool(BaseTool):
    """Daily Panchang and transit computation."""

    METADATA = ToolMetadata(
        name="panchang",
        description=(
            "Computes the Hindu Panchang (five limbs) for a given date, time, and location. "
            "Returns Tithi, Var (weekday), Nakshatra, Yoga, Karana, sunrise/sunset, "
            "moonrise/moonset, Rahu Kala, auspicious muhurtas, and active festivals."
        ),
        domains=["panchang", "muhurta", "tithi", "transit", "daily", "timing"],
        capabilities=["tithi", "nakshatra", "yoga", "karana", "muhurta", "sunrise", "festivals"],
        requires_chart=False,  # Works without natal chart — just needs lat/lon/datetime
    )

    async def execute(self, input_data: Dict[str, Any], context: Optional[Any] = None) -> Dict[str, Any]:
        try:
            data = astro_wrappers.get_panchang(input_data, context)
            return self.success(data)
        except Exception as exc:
            return self.error(str(exc))
