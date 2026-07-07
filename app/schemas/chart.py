"""
app/schemas/chart.py — Pydantic request/response schemas for Chart Generation API.
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional


class ChartRequest(BaseModel):
    """Payload for POST /api/v1/generate-chart."""

    session_id: str = Field(
        ...,
        description="Unique session ID to bind this chart to. Use the same ID for subsequent /chat calls.",
        examples=["user_abc123"],
    )
    name: Optional[str] = Field(
        default=None,
        description="User's name (optional, used for personalization).",
        examples=["Shivam"],
    )
    dob: str = Field(
        ...,
        description="Date of birth in DD-MM-YYYY format.",
        examples=["18-02-2002"],
    )
    tob: str = Field(
        ...,
        description="Time of birth in HH:MM (24-hour) format.",
        examples=["14:30"],
    )
    place: Optional[str] = Field(
        default=None,
        description="City of birth (used for display; lat/lon override for computation).",
        examples=["Delhi"],
    )
    lat: Optional[float] = Field(
        default=None,
        description="Latitude of birth place (-90 to 90).",
        examples=[28.61],
    )
    lon: Optional[float] = Field(
        default=None,
        description="Longitude of birth place (-180 to 180).",
        examples=[77.20],
    )
    lang: Optional[str] = Field(
        default="en",
        description="Language preference: 'en' (English) or 'hi' (Hindi).",
        examples=["en"],
    )

    @field_validator("lat")
    @classmethod
    def validate_lat(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and not (-90.0 <= v <= 90.0):
            raise ValueError("lat must be between -90 and 90")
        return v

    @field_validator("lon")
    @classmethod
    def validate_lon(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and not (-180.0 <= v <= 180.0):
            raise ValueError("lon must be between -180 and 180")
        return v

    @field_validator("lang")
    @classmethod
    def validate_lang(cls, v: str) -> str:
        if v not in ("en", "hi"):
            raise ValueError("lang must be 'en' or 'hi'")
        return v

    @field_validator("dob")
    @classmethod
    def validate_dob(cls, v: str) -> str:
        from datetime import datetime
        for fmt in ("%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d"):
            try:
                datetime.strptime(v, fmt)
                return v
            except ValueError:
                continue
        raise ValueError("dob must be in DD-MM-YYYY format (e.g. 18-02-2002)")

    @field_validator("tob")
    @classmethod
    def validate_tob(cls, v: str) -> str:
        from datetime import datetime
        try:
            datetime.strptime(v, "%H:%M")
            return v
        except ValueError:
            raise ValueError("tob must be in HH:MM format (e.g. 14:30)")


class ChartSummary(BaseModel):
    """Subset of chart data returned to the frontend after generation."""

    session_id:   str
    moon_sign:    Optional[str] = None
    lagna:        Optional[str] = None
    sun_sign:     Optional[str] = None
    current_dasha: Optional[str] = None


class GenerateChartRequest(BaseModel):
    """Explicit wrapper to match frontend payload expectations."""
    input_data: ChartRequest
