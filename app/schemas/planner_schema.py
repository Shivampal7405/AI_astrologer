from typing import Literal, Optional
from pydantic import BaseModel, Field

class PlannerOutput(BaseModel):
    intent: Literal["career", "marriage", "spiritual", "health", "timing", "general"] = Field(
        ..., description="The classified intent of the user query."
    )
    action: Literal["answer", "ask_clarification", "use_tool"] = Field(
        ..., description="The decided action for the agent to take."
    )
    tool: Optional[Literal["dashas", "transits", "panchang", "none"]] = Field(
        "none", description="The tool to use, if action is use_tool. Otherwise none."
    )
    reason: str = Field(
        ..., description="Human-readable explanation for this plan."
    )
