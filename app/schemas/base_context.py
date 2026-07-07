from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List

class MetaData(BaseModel):
    """Metadata representing the birth details for the chart."""
    dob: str
    tob: str
    lat: float
    lon: float
    lang: str = "en"

class BaseContext(BaseModel):
    """
    Standardized, validated, reusable object that holds ALL Kundali intelligence.
    Acts as the single source of truth for the entire AI pipeline.
    """
    meta: MetaData
    birth_chart: Dict[str, Any] = Field(..., description="Contains planets and houses")
    dashas: Dict[str, Any]
    aspects: Dict[str, Any]
    ashtakavarga: Dict[str, Any]
    panchang: Dict[str, Any]
    
    # Advanced Aggregations
    divisional_charts: Dict[str, Any] = Field(default_factory=dict)
    astrological_state: Optional[Dict[str, Any]] = None
    
    # Optional extensions for future features (e.g., Shadbala, Gochar)
    transits: Dict[str, Any] = Field(default_factory=dict)
    strength: Dict[str, Any] = Field(default_factory=dict)
