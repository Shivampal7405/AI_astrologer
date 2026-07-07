"""
app/api/dependencies.py — Singleton dependency providers for FastAPI DI.

Singletons are initialized once at startup and shared across all requests.
Never instantiate Orchestrator, MemoryManager, AgentRegistry, or ToolRegistry
inside a route function.
"""

import logging
from functools import lru_cache

from fastapi import Header, HTTPException, status

from app.memory import MemoryManager
from app.core.orchestrator import Orchestrator

logger = logging.getLogger("kundali.deps")


def verify_api_key(x_api_key: str = Header(default="")) -> None:
    """
    Optional API-key guard.  If API_KEY is set in the environment, every request
    must include a matching X-API-KEY header.  If API_KEY is empty (default),
    the gate is open (dev / demo mode).
    """
    from app.config import settings
    required = settings.API_KEY
    if required and x_api_key != required:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"status": "error", "message": "Invalid or missing X-API-KEY header."},
        )


@lru_cache(maxsize=1)
def get_memory_manager() -> MemoryManager:
    """
    Returns the application-wide MemoryManager singleton.
    FastAPI's Depends() will call this once and cache it for the lifetime
    of the process.
    """
    logger.info("[Dependencies] Initializing MemoryManager singleton.")
    return MemoryManager()


@lru_cache(maxsize=1)
def get_orchestrator() -> Orchestrator:
    """
    Returns the application-wide Orchestrator singleton.
    Injects the shared MemoryManager automatically.
    """
    logger.info("[Dependencies] Initializing Orchestrator singleton.")
    memory = get_memory_manager()
    return Orchestrator(memory_manager=memory)


@lru_cache(maxsize=1)
def get_agent_registry():
    """Returns the application-wide AgentRegistry singleton."""
    from app.agents.registry import AgentRegistry
    logger.info("[Dependencies] Initializing AgentRegistry singleton.")
    return AgentRegistry()


@lru_cache(maxsize=1)
def get_tool_registry():
    """Returns the application-wide ToolRegistry singleton."""
    from app.tools.registry import ToolRegistry
    logger.info("[Dependencies] Initializing ToolRegistry singleton.")
    return ToolRegistry()
