from datetime import datetime, timezone
from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

class OnboardingStage(str, Enum):
    ASK_NAME = "ASK_NAME"
    ASK_DOB = "ASK_DOB"
    ASK_TOB = "ASK_TOB"
    ASK_BIRTH_PLACE = "ASK_BIRTH_PLACE"
    READY_FOR_CHART = "READY_FOR_CHART"
    CONSULTATION = "CONSULTATION"

class SessionState(BaseModel):
    session_id: str
    user_name: Optional[str] = None
    dob: Optional[str] = None
    tob: Optional[str] = None
    birth_place: Optional[str] = None
    lat: Optional[float] = None
    lon: Optional[float] = None
    
    current_stage: OnboardingStage = OnboardingStage.ASK_NAME
    onboarding_completed: bool = False
    chart_generated: bool = False
    
    # Metadata for tracking
    last_updated: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    metadata: Dict[str, Any] = Field(default_factory=dict)
