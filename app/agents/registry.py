"""
app/agents/registry.py — Dynamic Agent Registry.

Design rules (strictly enforced):
  ✅ Agents are discovered from implementations/ at import time.
  ✅ New agent = create file + inherit BaseAgent. NO orchestrator edits.
  ❌ No hardcoded if/elif branching.
  ❌ No agent-specific logic here.

Usage (in orchestrator):
    registry = AgentRegistry()
    agent    = registry.get_agent("dr-priya")
    agent.run(request_context)
"""

from __future__ import annotations

import logging
from typing import Dict, List, Optional, Type

from app.agents.base_agent import AgentMetadata, BaseAgent

logger = logging.getLogger("kundali.agent_registry")


class AgentRegistry:
    """
    Central registry for all astrologer agents.

    Discovery
    ---------
    On first instantiation, auto-loads every class inside
    app/agents/implementations/ that:
      1. Inherits BaseAgent
      2. Defines a class-level METADATA attribute

    Agents are cached after first instantiation (lazy singleton per class).

    Orchestrator rule:
      ONLY use get_agent(). Never hardcode agent IDs inside the orchestrator.
    """

    # Class-level stores so all Orchestrator instances share one registry.
    _registry:    Dict[str, Type[BaseAgent]] = {}   # agent_id → class
    _cache:       Dict[str, BaseAgent]       = {}   # agent_id → instance
    _initialized: bool                       = False

    def __init__(self) -> None:
        if not AgentRegistry._initialized:
            AgentRegistry._discover()

    # Public API

    def get_agent(self, agent_id: str) -> BaseAgent:
        """
        Return a (lazily instantiated, cached) agent by ID.
        Falls back to 'pandit-ramesh' if the ID is unknown.
        """
        if agent_id not in self._registry:
            logger.warning(
                "Unknown agent_id %r — falling back to pandit-ramesh", agent_id
            )
            agent_id = "pandit-ramesh"

        if agent_id not in self._cache:
            cls = self._registry[agent_id]
            try:
                self._cache[agent_id] = cls()
                logger.debug("Instantiated agent %r → %s", agent_id, cls.__name__)
            except Exception as exc:
                logger.error("Failed to instantiate agent %r: %s", agent_id, exc)
                raise

        return self._cache[agent_id]

    def list_agents(self) -> List[str]:
        """Return all registered agent IDs."""
        return sorted(self._registry.keys())

    def list_metadata(self) -> List[AgentMetadata]:
        """Return metadata for every registered agent (used by /api/v1/agents)."""
        results: List[AgentMetadata] = []
        for agent_id, cls in sorted(self._registry.items()):
            if hasattr(cls, "METADATA"):
                results.append(cls.METADATA)
        return results

    def register(self, cls: Type[BaseAgent]) -> None:
        """
        Manually register an agent class.
        Useful for tests or dynamically loaded plugins.

        Example:
            registry.register(MyCustomAgent)
        """
        if not hasattr(cls, "METADATA"):
            raise ValueError(
                f"{cls.__name__} must define a class-level METADATA attribute "
                "of type AgentMetadata."
            )
        agent_id = cls.METADATA.agent_id
        self._registry[agent_id] = cls
        # Evict stale cache entry if class changed
        self._cache.pop(agent_id, None)
        logger.info("Registered agent: %r → %s", agent_id, cls.__name__)

    @classmethod
    def reset(cls) -> None:
        """
        Clear all registry state and force re-discovery on next instantiation.
        Call this in test teardown to prevent cross-test pollution.
        """
        cls._registry.clear()
        cls._cache.clear()
        cls._initialized = False

    # Internal Discovery

    @classmethod
    def _discover(cls) -> None:
        """
        Auto-load every BaseAgent subclass from the implementations package.
        Triggered once at first instantiation.
        """
        try:
            # Importing the package triggers implementations/__init__.py
            # which imports all concrete agent modules.
            import app.agents.implementations  # noqa: F401
        except ImportError as exc:
            logger.error("Failed to import agent implementations: %s", exc)

        # Walk every subclass of BaseAgent recursively
        count = 0
        for sub in _all_subclasses(BaseAgent):
            if hasattr(sub, "METADATA") and isinstance(sub.METADATA, AgentMetadata):
                agent_id = sub.METADATA.agent_id
                if agent_id not in cls._registry:
                    cls._registry[agent_id] = sub
                    logger.debug("Discovered agent: %r → %s", agent_id, sub.__name__)
                    count += 1

        logger.info("AgentRegistry: discovered %d agent(s): %s", count, sorted(cls._registry))
        cls._initialized = True


def _all_subclasses(base: type) -> List[type]:
    """Recursively collect all subclasses of *base*."""
    result = []
    for sub in base.__subclasses__():
        result.append(sub)
        result.extend(_all_subclasses(sub))
    return result
