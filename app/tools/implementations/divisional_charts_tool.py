"""
app/tools/implementations/divisional_charts_tool.py
"""

from typing import Dict, Any, Optional
from app.tools.base_tool import BaseTool, ToolMetadata
from app.tools import astro_wrappers

class DivisionalChartsTool(BaseTool):
    """
    Computes all major divisional charts (Vargas) for a birth profile.
    Supports D1 through D60.
    """
    METADATA = ToolMetadata(
        name="divisional_charts",
        description="Calculates D1, D2, D3, D4, D7, D9, D10, D12, D16, D20, D24, D27, D30, D40, D45, D60 charts.",
        domains=["divisional_charts", "vargas", "specialized_analysis"],
        capabilities=["d2", "d9", "d10", "all_vargas"],
        requires_chart=True
    )

    async def execute(self, input_data: Dict[str, Any], context: Optional[Any] = None) -> Dict[str, Any]:
        try:
            data = astro_wrappers.get_divisional_charts(input_data, context)
            return self.success(data)
        except Exception as exc:
            return self.error(str(exc))
