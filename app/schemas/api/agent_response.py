"""
app/schemas/api/agent_response.py — Strict schemas for Agent Discovery API.
"""

from typing import List
from pydantic import BaseModel, Field


class AgentMetadata(BaseModel):
    """Core metadata for an individual astrologer agent."""
    id: str = Field(..., description="Unique slug for the agent.")
    name: str = Field(..., description="Display name of the astrologer.")
    specialization: str = Field(..., description="Primary area of expertise.")
    description: str = Field(..., description="Short bio or methodology description.")
    avatar: str = Field(default="🧿", description="Emoji or URL for the agent's icon.")


class AgentsResponseData(BaseModel):
    """The 'data' envelope for the agents list."""
    agents: List[AgentMetadata]
    count: int


class AgentsResponse(BaseModel):
    """Standardized success envelope for /api/v1/agents."""
    status: str = Field(default="success")
    data: AgentsResponseData
    message: str
