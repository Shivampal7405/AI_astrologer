"""
AstrologicalState Schema: Single source of truth for deterministic timing.
Defines typed Pydantic models for dasha, transit, and planetary activation states.
The LLM only interprets this data; it never performs the calculations.
"""

from __future__ import annotations

from datetime import datetime, date
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


# Sub-models

class DashaPeriod(BaseModel):
    """A single Vimshottari dasha period (Maha, Antar, or Pratyantar)."""
    planet: str = Field(..., description="The ruling planet of this period (e.g. 'Saturn')")
    start_date: str = Field(..., description="ISO-format start date of this period")
    end_date: str = Field(..., description="ISO-format end date of this period")
    remaining_days: Optional[int] = Field(None, description="Days remaining in this period as of the query date")
    is_active: bool = Field(default=False, description="Whether this period is currently active")


class DashaState(BaseModel):
    """Complete Vimshottari dasha state as of the query datetime."""
    mahadasha: DashaPeriod = Field(..., description="Active Mahadasha (major period)")
    antardasha: Optional[DashaPeriod] = Field(None, description="Active Antardasha (sub-period)")
    pratyantar: Optional[DashaPeriod] = Field(None, description="Active Pratyantar Dasha (sub-sub-period)")
    upcoming_transitions: List[Dict[str, str]] = Field(
        default_factory=list,
        description="Next 3 upcoming dasha transitions [{planet, type, date}]"
    )


class TransitState(BaseModel):
    """A single planet's current transit position relative to natal chart."""
    planet: str = Field(..., description="Planet name (e.g. 'Saturn')")
    current_sign: str = Field(..., description="Current transit sign (e.g. 'Aquarius')")
    current_degree: float = Field(..., description="Degree within the sign (0.0–30.0)")
    is_retrograde: bool = Field(default=False, description="Whether the planet is retrograde")
    house_from_lagna: int = Field(..., description="House number from natal ascendant (1–12)")
    aspects_natal_planets: List[str] = Field(
        default_factory=list,
        description="Natal planets aspected by this transit planet"
    )
    transit_type: str = Field(
        default="normal",
        description="Type of transit significance: 'normal', 'major', 'critical'"
    )


class UpcomingTransition(BaseModel):
    """An upcoming dasha or transit change within the prediction window."""
    event_type: str = Field(..., description="'dasha_change' | 'sign_ingress' | 'retrograde'")
    planet: str = Field(..., description="Planet involved")
    description: str = Field(..., description="Human-readable description")
    estimated_date: str = Field(..., description="ISO-format estimated date")
    significance: str = Field(
        default="moderate",
        description="'high' | 'moderate' | 'low'"
    )


# Root model

class AstrologicalState(BaseModel):
    """
    Complete deterministic astrological timing state for a single consultation.

    Built BEFORE the LLM sees anything.
    The LLM ONLY interprets this — it NEVER recalculates.
    """

    # --- Temporal context ---
    current_datetime: str = Field(
        ...,
        description="ISO 8601 timezone-aware datetime of the query (e.g. '2026-05-08T13:28:10+05:30')"
    )
    timezone: str = Field(
        ...,
        description="IANA timezone string (e.g. 'Asia/Kolkata')"
    )
    current_date: str = Field(..., description="Date portion: YYYY-MM-DD")
    current_time: str = Field(..., description="Time portion: HH:MM")

    # --- Dasha state ---
    dasha: DashaState = Field(..., description="Complete Vimshottari dasha state")

    # --- Transit state ---
    major_transits: List[TransitState] = Field(
        default_factory=list,
        description="Current positions of slow-moving planets (Saturn, Jupiter, Rahu/Ketu, Mars)"
    )

    # --- Activated houses ---
    active_house_triggers: List[int] = Field(
        default_factory=list,
        description="House numbers currently activated by transits or dashas (1–12)"
    )

    # --- Planetary activations ---
    active_planetary_activations: List[str] = Field(
        default_factory=list,
        description="Natal planets currently being aspected/transited (e.g. ['Sun', 'Venus'])"
    )

    # --- Upcoming events ---
    upcoming_transitions: List[UpcomingTransition] = Field(
        default_factory=list,
        description="Significant astrological changes in the next 6 months"
    )
    prediction_window: str = Field(
        default="6 months",
        description="The forward-looking window for which this state is valid"
    )

    # --- Override metadata (for testing) ---
    is_simulated: bool = Field(
        default=False,
        description="True when built with an override datetime (testing/future predictions)"
    )
    simulated_for: Optional[str] = Field(
        None,
        description="ISO datetime this state was simulated for, if is_simulated=True"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "current_datetime": "2026-05-08T13:28:10+05:30",
                "timezone": "Asia/Kolkata",
                "current_date": "2026-05-08",
                "current_time": "13:28",
                "dasha": {
                    "mahadasha": {
                        "planet": "Saturn",
                        "start_date": "2023-01-01",
                        "end_date": "2042-01-01",
                        "remaining_days": 5720,
                        "is_active": True,
                    },
                    "antardasha": None,
                    "pratyantar": None,
                    "upcoming_transitions": [],
                },
                "major_transits": [],
                "active_house_triggers": [10, 11],
                "active_planetary_activations": ["Sun", "Jupiter"],
                "upcoming_transitions": [],
                "prediction_window": "6 months",
                "is_simulated": False,
                "simulated_for": None,
            }
        }
    )
