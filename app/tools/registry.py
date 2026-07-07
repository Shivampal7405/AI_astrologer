from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Dict, List, Optional, Type

from app.tools.base_tool import BaseTool, ToolMetadata

logger = logging.getLogger("kundali.tool_registry")


class ToolRegistry:
    _registry:    Dict[str, Type[BaseTool]] = {}
    _instances:   Dict[str, BaseTool]       = {}
    _initialized: bool                      = False

    def __init__(self) -> None:
        self.cache: Dict[str, Any] = {}
        if not ToolRegistry._initialized:
            ToolRegistry._discover()

    # Public API

    def execute(self, tool_name: str, input_data: Dict[str, Any], context: Optional[Any] = None) -> Dict[str, Any]:
        """
        Execute a tool by name (synchronous, backward-compatible).
        """
        cache_key = (
            f"{tool_name}:{input_data.get('dob', '')}:{input_data.get('tob', '')}"
            f":{input_data.get('lat', '')}:{input_data.get('lon', '')}:{input_data.get('lang', 'en')}"
        )
        if cache_key in self.cache:
            logger.debug("Cache hit for %s", tool_name)
            return {"status": "success", "data": self.cache[cache_key]}

        tool = self._get_tool(tool_name)
        if tool is None:
            logger.error("Unknown tool requested: %s", tool_name)
            return {"status": "error", "message": f"Unknown tool: {tool_name}"}

        logger.info("Executing tool: %s", tool_name)
        try:
            result = tool.execute_sync(input_data, context)
            if result.get("status") == "success":
                self.cache[cache_key] = result["data"]
            return result
        except Exception as exc:
            logger.exception("Tool %s raised unexpectedly: %s", tool_name, exc)
            return {"status": "error", "message": str(exc)}

    async def execute_async(self, tool_name: str, input_data: Dict[str, Any], context: Optional[Any] = None) -> Dict[str, Any]:
        """
        Execute a tool by name asynchronously with built-in timeout protection.
        """
        cache_key = (
            f"{tool_name}:{input_data.get('dob', '')}:{input_data.get('tob', '')}"
            f":{input_data.get('lat', '')}:{input_data.get('lon', '')}:{input_data.get('lang', 'en')}"
        )
        if cache_key in self.cache:
            logger.debug("Cache hit for %s (async)", tool_name)
            return {"status": "success", "data": self.cache[cache_key]}

        tool = self._get_tool(tool_name)
        if tool is None:
            logger.error("Unknown tool requested: %s", tool_name)
            return {"status": "error", "message": f"Unknown tool: {tool_name}"}

        logger.debug("Executing tool asynchronously: %s", tool_name)
        try:
            # Enforce tool-level timeout protection (10.0 seconds limit)
            result = await asyncio.wait_for(tool.execute(input_data, context), timeout=15.0)
            if result.get("status") == "success":
                self.cache[cache_key] = result["data"]
            return result
        except asyncio.TimeoutError:
            logger.error("Tool %s execution timed out after 15s", tool_name)
            return {"status": "error", "message": f"Tool '{tool_name}' execution timed out after 15 seconds."}
        except Exception as exc:
            logger.exception("Tool %s async run failed: %s", tool_name, exc)
            return {"status": "error", "message": str(exc)}

    async def run_all(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the standard core tool set asynchronously and return a unified dict.
        """
        from app.tools.astro_context import AstroCalculationContext

        start_all = time.perf_counter()
        logger.info("ToolRegistry.run_all() (async) starting for dob=%s", input_data.get("dob"))
        
        # 1. PREPARE THE SHARED CONTEXT ONCE
        context = AstroCalculationContext(input_data)
        context.prepare()

        # 2. RUN ALL TOOLS IN PARALLEL WITH SHARED CONTEXT
        tasks_map = {
            "birth_chart":       self.execute_async("birth_chart",       input_data, context),
            "dashas":            self.execute_async("dashas",            input_data, context),
            "aspects":           self.execute_async("aspects",           input_data, context),
            "ashtakavarga":      self.execute_async("ashtakavarga",      input_data, context),
            "panchang":          self.execute_async("panchang",          input_data, context),
            "divisional_charts": self.execute_async("divisional_charts", input_data, context),
        }
        
        keys = list(tasks_map.keys())
        results = await asyncio.gather(*[tasks_map[k] for k in keys])
        
        output = {"meta": input_data}
        for i, key in enumerate(keys):
            output[key] = self._extract(results[i])
            
        elapsed = (time.perf_counter() - start_all) * 1000
        logger.info("ToolRegistry.run_all() COMPLETED in %.2fms", elapsed)
        return output

    def get_tool(self, tool_name: str) -> Optional[BaseTool]:
        """Return a tool instance by name (None if unknown)."""
        return self._get_tool(tool_name)

    def list_tools(self) -> List[str]:
        """Return all registered tool names."""
        return sorted(self._registry.keys())

    def list_metadata(self) -> List[ToolMetadata]:
        """Return metadata for every registered tool (used by planner)."""
        return [
            cls.METADATA
            for cls in self._registry.values()
            if hasattr(cls, "METADATA")
        ]

    def register(self, cls: Type[BaseTool]) -> None:
        """
        Manually register a tool class (useful for tests / plugins).

        Example:
            registry.register(MyCustomTool)
        """
        if not hasattr(cls, "METADATA"):
            raise ValueError(
                f"{cls.__name__} must define a class-level METADATA attribute "
                "of type ToolMetadata."
            )
        name = cls.METADATA.name
        self._registry[name] = cls
        self._instances.pop(name, None)
        logger.info("Registered tool: %r → %s", name, cls.__name__)

    # Internal

    def _get_tool(self, name: str) -> Optional[BaseTool]:
        if name not in self._registry:
            # Try alias: "transits" → "panchang"
            if name == "transits":
                name = "panchang"
            else:
                return None
        if name not in self._instances:
            self._instances[name] = self._registry[name]()
        return self._instances[name]

    @staticmethod
    def _extract(result: Dict[str, Any]) -> Dict[str, Any]:
        if result.get("status") == "success":
            data = result.get("data")
            if data is None:
                logger.warning("Tool returned success but 'data' is None")
                return {}
            return data
        logger.warning("Tool returned error: %s", result.get("message", "unknown"))
        return {}

    @classmethod
    def _discover(cls) -> None:
        """Auto-load every BaseTool subclass from the implementations package."""
        try:
            import app.tools.implementations  # noqa: F401 — triggers __init__.py
        except ImportError as exc:
            logger.error("Failed to import tool implementations: %s", exc)

        count = 0
        for sub in _all_subclasses(BaseTool):
            if hasattr(sub, "METADATA") and isinstance(sub.METADATA, ToolMetadata):
                name = sub.METADATA.name
                if name not in cls._registry:
                    cls._registry[name] = sub
                    logger.debug("Discovered tool: %r → %s", name, sub.__name__)
                    count += 1

        logger.info("ToolRegistry: discovered %d tool(s): %s", count, sorted(cls._registry))
        cls._initialized = True


def _all_subclasses(base: type) -> List[type]:
    result = []
    for sub in base.__subclasses__():
        result.append(sub)
        result.extend(_all_subclasses(sub))
    return result
