"""
app/agents/__init__.py — Public surface of the agents package.

Import order matters here:
  1. base_agent first (no dependencies on other agents)
  2. implementations (concrete classes define themselves)
  3. registry last (discovers implementations via __subclasses__)
"""
from app.agents.base_agent import BaseAgent, AgentMetadata, AgentCapability
from app.agents.astrologer_agent import AstrologerAgent   # backward-compat shim
from app.agents.registry import AgentRegistry             # new dynamic registry

__all__ = [
    "BaseAgent",
    "AgentMetadata",
    "AgentCapability",
    "AstrologerAgent",
    "AgentRegistry",
]
