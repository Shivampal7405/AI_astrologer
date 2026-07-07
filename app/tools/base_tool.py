"""
BaseTool: Abstract base class for all astrological tools.
Enforces standardized metadata and output schemas {status, data/message}.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class ToolMetadata:
    """
    Immutable metadata record for an astrological tool.
    Used by ToolRegistry for discovery and by the planner for intelligent
    tool selection (future: planner reads metadata to decide which tools to call).
    """

    __slots__ = (
        "name",
        "description",
        "domains",
        "capabilities",
        "requires_chart",
    )

    def __init__(
        self,
        name: str,
        description: str,
        domains: List[str],
        capabilities: List[str],
        requires_chart: bool = True,
    ) -> None:
        self.name           = name
        self.description    = description
        self.domains        = domains
        self.capabilities   = capabilities
        self.requires_chart = requires_chart

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name":           self.name,
            "description":    self.description,
            "domains":        self.domains,
            "capabilities":   self.capabilities,
            "requires_chart": self.requires_chart,
        }


class BaseTool(ABC):
    """
    Abstract base class — every astrological tool MUST inherit this.

    Contract
    --------
    execute(input_data) → {"status": "success", "data": {...}}
                        | {"status": "error",   "message": "..."}

    Subclasses MUST:
      1. Define class-level METADATA = ToolMetadata(...)
      2. Implement execute()

    Subclasses MUST NOT:
      • Perform LLM calls
      • Contain session or memory logic
      • Import the orchestrator
    """

    # Every concrete tool must set this at class level.
    METADATA: ToolMetadata

    # Abstract Contract

    @abstractmethod
    async def execute(self, input_data: Dict[str, Any], context: Optional[Any] = None) -> Dict[str, Any]:
        """
        Run the tool computation.

        Args:
            input_data: Dict containing at minimum dob, tob, lat, lon, lang.
            context: Optional pre-computed AstroCalculationContext.

        Returns:
            {"status": "success", "data": {...}}   on success
            {"status": "error",   "message": "..."} on failure
        """
        ...

    # Sync Wrapper (backward-compatible)

    def execute_sync(self, input_data: Dict[str, Any], context: Optional[Any] = None) -> Dict[str, Any]:
        """
        Synchronous wrapper around execute().
        Used by ToolRegistry.execute() which is still called synchronously
        from the existing orchestrator/context-builder paths.
        """
        import asyncio
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # Inside an async context (FastAPI) — use run_in_executor pattern
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                    future = pool.submit(asyncio.run, self.execute(input_data, context))
                    return future.result()
            else:
                return loop.run_until_complete(self.execute(input_data, context))
        except RuntimeError:
            return asyncio.run(self.execute(input_data, context))

    # Helpers available to all tool implementations

    @staticmethod
    def success(data: Any) -> Dict[str, Any]:
        return {"status": "success", "data": data}

    @staticmethod
    def error(message: str) -> Dict[str, Any]:
        return {"status": "error", "message": message}

    def __repr__(self) -> str:
        name = self.METADATA.name if hasattr(self, "METADATA") else "?"
        return f"<{self.__class__.__name__} name={name!r}>"
