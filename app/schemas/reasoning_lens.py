"""
app/schemas/reasoning_lens.py — Explicit contract for agent reasoning lens.

A lens defines HOW an agent reads the chart, never WHAT it can see.
All agents receive the identical, immutable BaseContext (source of truth).
The lens only adjusts priority, weight, and attention — never visibility.
"""

from dataclasses import dataclass, field
from typing import Dict, List

_ALL_PLANETS: List[str] = [
    "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"
]
_ALL_HOUSES: List[int] = list(range(1, 13))

# Minimum conflict score that forces cross-domain surfacing.
# If a non-primary signal scores >= this, it must appear in the response.
CROSS_DOMAIN_THRESHOLD: int = 2


@dataclass
class ReasoningLens:
    """
    Weighted attention lens for a single agent.

    primary_houses / primary_planets  → full analysis, domain-weight applied
    All other houses / planets         → still analyzed; only surface when
                                         signal strength crosses threshold
    """

    domain: str
    primary_houses: List[int]
    primary_planets: List[str]
    all_houses: List[int]          = field(default_factory=lambda: list(range(1, 13)))
    all_planets: List[str]         = field(default_factory=lambda: list(_ALL_PLANETS))
    reasoning_order: List[str]     = field(default_factory=lambda: ["house", "house_lord", "dasha", "transit"])
    domain_weight: float           = 2.0   # multiplier for primary signals in scoring
    cross_domain_threshold: int    = CROSS_DOMAIN_THRESHOLD

    # Helpers

    def is_primary_house(self, house_num: int) -> bool:
        return house_num in self.primary_houses

    def is_primary_planet(self, planet_name: str) -> bool:
        return planet_name in self.primary_planets


# Domain defaults — agents can override these via astrologers_config.py

DOMAIN_PRIMARY_HOUSES: Dict[str, List[int]] = {
    "career":    [10, 6, 2, 11],
    "marriage":  [7, 4, 5, 2],
    "spiritual": [8, 12, 9, 1],
    "modern":    [11, 5, 3, 10],
    "health":    [1, 6, 8, 12],
    "general":   _ALL_HOUSES,
}

DOMAIN_PRIMARY_PLANETS: Dict[str, List[str]] = {
    "career":    ["Saturn", "Mercury", "Sun", "Jupiter"],
    "marriage":  ["Venus", "Moon", "Jupiter", "Mars"],
    "spiritual": ["Ketu", "Jupiter", "Saturn", "Moon"],
    "modern":    ["Mercury", "Rahu", "Venus", "Jupiter"],
    "health":    ["Sun", "Moon", "Mars", "Saturn"],
    "general":   _ALL_PLANETS,
}
