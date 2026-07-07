from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

from app.schemas.reasoning_trace import ReasoningTrace
from app.schemas.astrological_state import AstrologicalState

class RequestContext(BaseModel):
    """
    Unified Request Context.
    This object is passed down from the API layer through the Orchestrator,
    Planner, Reasoner, and Agent, replacing loose dictionary passing.
    """
    request_id: str = Field(..., description="Unique identifier for this specific request execution.")
    session_id: str = Field(..., description="Unique identifier for the session.")
    tenant_id: str = Field(default="default", description="Tenant identifier for multi-tenancy.")
    agent_id: Optional[str] = Field(None, description="The ID of the specific agent handling the request, if any.")
    user_input: str = Field(..., description="The raw user message or query.")
    base_context: Optional[Dict[str, Any]] = Field(default_factory=dict, description="The astrological base context (birth chart data, etc).")
    history: List[Dict[str, Any]] = Field(default_factory=list, description="Conversation history.")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional contextual metadata.")
    trace: Optional[ReasoningTrace] = Field(None, description="Internal reasoning trace for debugging and observability.")
    astrological_state: Optional[AstrologicalState] = Field(None, description="Deterministic astrological timing state (dasha, transits, etc). Built before LLM reasoning.")
    session_state: Optional[Any] = Field(None, description="Current session onboarding/chart state. Populated by orchestrator after loading from memory.")
    temp_data: Dict[str, Any] = Field(default_factory=dict, description="Temporary context storage for execution variables.")

    def get_temp_data(self, key: str, default: Any = None) -> Any:
        """Fetch a value from temporary context storage."""
        return self.temp_data.get(key, default)

    def set_temp_data(self, key: str, value: Any) -> None:
        """Store a value in temporary context storage."""
        self.temp_data[key] = value