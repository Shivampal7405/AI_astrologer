"""
app/core/context_builder.py — Builds the BaseContext from all astro tools.

Accepts an optional injected ToolRegistry so the caller (Orchestrator) can
share one singleton registry — and therefore one shared tool-result cache —
across the whole request lifecycle.
"""

import logging
from typing import Dict, Any, Optional

from app.tools.registry import ToolRegistry
from app.schemas.base_context import BaseContext, MetaData

logger = logging.getLogger("kundali.context_builder")


class BaseContextBuilder:
    """
    Constructs the BaseContext object by executing all tools via the
    ToolRegistry exactly once per session.

    Accepts an optional ``registry`` argument so the Orchestrator can inject
    the DI singleton and share its result cache across all code paths.
    """

    def __init__(self, registry: Optional[ToolRegistry] = None):
        # Use injected singleton when provided; otherwise fall back to a
        # private instance (still correct, just loses cross-caller caching).
        self.registry = registry or ToolRegistry()

    async def build(self, input_data: Dict[str, Any]) -> BaseContext:
        """
        Build and return a validated BaseContext.
          1. Calls ToolRegistry.run_all() (async, parallel execution)
          2. Extracts and normalises data
          3. Constructs and validates the Pydantic BaseContext object
        """
        raw_output = await self.registry.run_all(input_data)

        def _safe_coord(v) -> float:
            try:
                return float(v) if v is not None else 0.0
            except (ValueError, TypeError):
                return 0.0

        meta_dict = raw_output.get("meta", {})
        meta = MetaData(
            dob=meta_dict.get("dob", ""),
            tob=meta_dict.get("tob", ""),
            lat=_safe_coord(meta_dict.get("lat")),
            lon=_safe_coord(meta_dict.get("lon")),
            lang=meta_dict.get("lang", "en"),
        )

        context = BaseContext(
            meta=meta,
            birth_chart=raw_output.get("birth_chart", {}),
            dashas=raw_output.get("dashas", {}),
            aspects=raw_output.get("aspects", {}),
            ashtakavarga=raw_output.get("ashtakavarga", {}),
            panchang=raw_output.get("panchang", {}),
            divisional_charts=raw_output.get("divisional_charts", {}).get("charts", {}),
            transits={},
            strength={},
        )

        return context
