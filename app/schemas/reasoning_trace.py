from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class ReasoningTrace(BaseModel):
    request_id: str = Field(..., description="Unique ID for this request trace.")
    planner_decision: Optional[Dict[str, Any]] = Field(None)
    tools_used: List[Dict[str, Any]] = Field(default_factory=list)
    reasoning_steps: List[str] = Field(default_factory=list)
    conflicts: List[str] = Field(default_factory=list)
    contradictions: List[str] = Field(default_factory=list)
    confidence: Optional[str] = Field(None)
    timing_ms: Dict[str, float] = Field(default_factory=dict)

    def add_timing(self, step: str, elapsed_ms: float) -> None:
        self.timing_ms[step] = elapsed_ms
