"""
app/schemas/api/chat_request.py
Unified request model for both standard and streaming chat endpoints.
"""
from typing import Optional
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """
    Unified chat request schema with strict Pydantic validation.
    """
    session_id: str = Field(
        ...,
        min_length=1,
        description="Unique session identifier to maintain conversation state and memory across turns.",
        examples=["user_session_99"],
    )
    message: str = Field(
        ...,
        min_length=1,
        description="The user's query or message in natural language.",
        examples=["What does my 10th house say about my career?"],
    )
    agent_id: Optional[str] = Field(
        default=None,
        description="ID of the specific astrologer agent to target (e.g. 'dr-priya', 'pandit-ramesh').",
        examples=["dr-priya"],
    )
    stream: bool = Field(
        default=False,
        description="Whether to stream the response chunks using Server-Sent Events (SSE).",
    )
    tenant_id: Optional[str] = Field(
        default=None,
        description="Optional tenant identifier for multi-tenant setups and future extensibility.",
    )

    model_config = {
        "populate_by_name": True,
        "json_schema_extra": {
            "example": {
                "session_id": "session_12345",
                "message": "Tell me about my career opportunities.",
                "agent_id": "dr-priya",
                "stream": True,
                "tenant_id": "tenant_default"
            }
        }
    }
