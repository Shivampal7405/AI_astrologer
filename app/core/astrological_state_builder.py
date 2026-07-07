"""
AstrologicalStateBuilder: Deterministic real-time astrology state engine.
Computes dasha timing, transitions, and planetary transits using Swiss Ephemeris.

Rules:
- Strictly deterministic; zero LLM calls or inference.
- Computes state before agent reasoning to ensure factual grounding.
- Supports historical/future simulation via datetime overrides.
"""

from __future__ import annotations

import sys
import os
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

logger = logging.getLogger("kundali.astro_state")

# Ensure the raw tools are importable
_RAW_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "raw")
if _RAW_DIR not in sys.path:
    sys.path.insert(0, _RAW_DIR)

from app.schemas.astrological_state import (
    AstrologicalState,
    DashaState,
    DashaPeriod,
    TransitState,
    UpcomingTransition,
)
import app.tools.raw.panchang as _panchang
import app.tools.raw.calculate_dashas as _dasha_engine


# SIGN NAME → NUMBER mapping (Vedic, 1-based)

_SIGN_INDEX: Dict[str, int] = {
    "aries": 1, "mesh": 1, "mesha": 1,
    "taurus": 2, "vrishabh": 2, "vrishabha": 2,
    "gemini": 3, "mithun": 3, "mithuna": 3,
    "cancer": 4, "kark": 4, "karka": 4,
    "leo": 5, "simha": 5,
    "virgo": 6, "kanya": 6,
    "libra": 7, "tula": 7,
    "scorpio": 8, "vrishchik": 8, "vrishchika": 8,
    "sagittarius": 9, "dhanu": 9,
    "capricorn": 10, "makar": 10, "makara": 10,
    "aquarius": 11, "kumbh": 11, "kumbha": 11,
    "pisces": 12, "meen": 12, "meena": 12,
}

# Slow-moving planets to track for transits (by planet index in panchang output)
# Panchang planet order: 0=Ascendant, 1=Sun, 2=Moon, 3=Mars, 4=Mercury,
#                        5=Jupiter, 6=Venus, 7=Saturn, 8=Rahu, 9=Uranus(?), 10=Ketu
_TRANSIT_PLANETS: List[Tuple[int, str]] = [
    (7, "Saturn"),
    (5, "Jupiter"),
    (8, "Rahu"),
    (10, "Ketu"),
    (3, "Mars"),
]

_DEFAULT_TZ = "Asia/Kolkata"


def _sign_name(rashi_obj: Any) -> str:
    """Extract plain lowercase sign name from a rashi dict or object."""
    if isinstance(rashi_obj, dict):
        raw = rashi_obj.get("name", "")
    elif hasattr(rashi_obj, "name"):
        raw = rashi_obj.name
    else:
        raw = str(rashi_obj)
    # Strip parenthetical like "Aries (Mesh)" → "aries"
    return raw.split("(")[0].strip().lower()


def _sign_number(sign: str) -> int:
    """Convert sign name to house number index (1-based)."""
    return _SIGN_INDEX.get(sign.lower().split("(")[0].strip(), 0)


def _days_between(iso_start: str, iso_end: str, query_iso: str) -> int:
    """Return days remaining from query_iso to iso_end (positive = future)."""
    try:
        end = datetime.fromisoformat(iso_end)
        now = datetime.fromisoformat(query_iso.replace("Z", "+00:00"))
        # Make naive if needed
        if end.tzinfo is None and now.tzinfo is not None:
            now = now.replace(tzinfo=None)
        elif end.tzinfo is not None and now.tzinfo is None:
            end = end.replace(tzinfo=None)
        return max(0, (end - now).days)
    except Exception:
        return 0


class AstrologicalStateBuilder:
    """
    Builds a fully deterministic AstrologicalState object.

    Usage:
        builder = AstrologicalStateBuilder()
        state = builder.build(
            input_data={"dob": "...", "tob": "...", "lat": ..., "lon": ...},
            base_context=context_dict,            # already-computed chart data
            override_datetime=None,               # or datetime for testing
            timezone_str="Asia/Kolkata",
        )
    """

    def build(
        self,
        input_data: Dict[str, Any],
        base_context: Optional[Dict[str, Any]] = None,
        override_datetime: Optional[datetime] = None,
        timezone_str: str = _DEFAULT_TZ,
    ) -> AstrologicalState:
        """
        Main entry point.

        Args:
            input_data:        Birth data dict (dob, tob, lat, lon).
            base_context:      Pre-built chart data (from ToolRegistry).
            override_datetime: Use this datetime instead of now() (for testing).
            timezone_str:      IANA timezone string.

        Returns:
            AstrologicalState — fully deterministic, reproducible.
        """
        is_simulated = override_datetime is not None
        tz = ZoneInfo(timezone_str)

        # --- 1. Establish query datetime ---
        if override_datetime:
            if override_datetime.tzinfo is None:
                # If naive, assume it's already in the target timezone (standard for our tests)
                query_dt = override_datetime.replace(tzinfo=tz)
            else:
                query_dt = override_datetime.astimezone(tz)
        else:
            query_dt = datetime.now(tz)

        query_iso = query_dt.isoformat()
        query_date = query_dt.strftime("%Y-%m-%d")
        query_time = query_dt.strftime("%H:%M")

        logger.info(f"[AstrologicalStateBuilder] Building state for {query_iso} (simulated={is_simulated})")

        # --- 2. Parse natal datetime & set geopos ---
        birth_dt = self._parse_birth_dt(input_data)
        self._last_birth_dt = birth_dt
        lat = float(input_data.get("lat", 28.6139))
        lon = float(input_data.get("lon", 77.2090))
        _panchang.set_geopos((lon, lat, 0))

        # --- 3. Compute Vimshottari dashas from natal data ---
        dasha_state = self._build_dasha_state(birth_dt, query_iso)

        # --- 4. Compute current transit positions ---
        major_transits, house_triggers, planet_activations = self._build_transit_state(
            query_dt, lat, lon, base_context
        )

        # --- 5. Build upcoming transitions (next 6 months dasha transitions) ---
        upcoming = self._build_upcoming_transitions(birth_dt, query_dt, lat, lon)

        return AstrologicalState(
            current_datetime=query_iso,
            timezone=timezone_str,
            current_date=query_date,
            current_time=query_time,
            dasha=dasha_state,
            major_transits=major_transits,
            active_house_triggers=sorted(list(set(house_triggers))),
            active_planetary_activations=sorted(list(set(planet_activations))),
            upcoming_transitions=upcoming,
            prediction_window="6 months",
            is_simulated=is_simulated,
            simulated_for=query_iso if is_simulated else None,
        )

    # Dasha computation

    def _parse_birth_dt(self, input_data: Dict[str, Any]) -> datetime:
        dob = input_data.get("dob", "")
        tob = input_data.get("tob", "00:00")
        for fmt in ["%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"]:
            try:
                date_obj = datetime.strptime(dob, fmt)
                time_obj = datetime.strptime(tob, "%H:%M").time()
                return datetime.combine(date_obj, time_obj)
            except ValueError:
                continue
        raise ValueError(f"Cannot parse birth date/time: {dob} {tob}")

    def _build_dasha_state(self, birth_dt: datetime, query_iso: str) -> DashaState:
        """Compute Mahadasha + Antardasha + upcoming transitions."""
        try:
            # Get Moon longitude at birth
            kalas, events, planets, houses, festivals = _panchang.panchang(birth_dt, "en", whole_date=False)
            moon_long = planets[2].longitude   # index 2 = Moon

            # Full Vimshottari dasha sequence
            dashas = _dasha_engine.calculate_vimshottari_dasha(birth_dt, moon_long)

            # Convert to ISO strings
            for d in dashas:
                if not isinstance(d["start"], str):
                    d["start"] = d["start"].isoformat()
                if not isinstance(d["end"], str):
                    d["end"] = d["end"].isoformat()

            # Find active Mahadasha
            active_maha = self._find_active_dasha(dashas, query_iso)

            if not active_maha:
                # Edge case: use first dasha
                active_maha = dashas[0] if dashas else None

            if not active_maha:
                raise ValueError("Could not determine active Mahadasha")

            maha_period = DashaPeriod(
                planet=active_maha["lord"],
                start_date=active_maha["start"],
                end_date=active_maha["end"],
                remaining_days=_days_between(active_maha["start"], active_maha["end"], query_iso),
                is_active=True,
            )

            # Compute Antardasha within the active Mahadasha
            antar_period = self._compute_antardasha(birth_dt, moon_long, active_maha, query_iso)

            # Upcoming transitions (next 3 mahadasha changes)
            upcoming_maha = self._find_upcoming_dashas(dashas, query_iso, limit=3)

            return DashaState(
                mahadasha=maha_period,
                antardasha=antar_period,
                pratyantar=None,  # Pratyantar requires further subdivision — future work
                upcoming_transitions=upcoming_maha,
            )

        except Exception as e:
            logger.warning(f"[AstrologicalStateBuilder] Dasha computation failed: {e}")
            # Return a safe fallback
            return DashaState(
                mahadasha=DashaPeriod(
                    planet="Unknown",
                    start_date=query_iso,
                    end_date=query_iso,
                    remaining_days=0,
                    is_active=True,
                ),
                upcoming_transitions=[],
            )

    @staticmethod
    def _parse_naive(iso_str: str) -> datetime:
        """Parse an ISO-format string to a naive datetime, stripping timezone info."""
        dt = datetime.fromisoformat(iso_str)
        return dt.replace(tzinfo=None) if dt.tzinfo is not None else dt

    def _find_active_dasha(self, dashas: List[Dict], query_iso: str) -> Optional[Dict]:
        """Return the dasha dict whose start ≤ query < end (datetime-safe comparison)."""
        query_dt = self._parse_naive(query_iso)
        for d in dashas:
            start_dt = self._parse_naive(d["start"])
            end_dt   = self._parse_naive(d["end"])
            if start_dt <= query_dt < end_dt:
                return d
        return None

    def _find_upcoming_dashas(self, dashas: List[Dict], query_iso: str, limit: int = 3) -> List[Dict[str, str]]:
        """Return next N dashas that start AFTER the query date (datetime-safe comparison)."""
        query_dt = self._parse_naive(query_iso)
        result = []
        for d in dashas:
            if self._parse_naive(d["start"]) > query_dt and len(result) < limit:
                result.append({
                    "planet": d["lord"],
                    "type": "mahadasha",
                    "date": d["start"],
                })
        return result

    def _compute_antardasha(
        self,
        birth_dt: datetime,
        moon_long: float,
        active_maha: Dict[str, Any],
        query_iso: str,
    ) -> Optional[DashaPeriod]:
        """
        Compute the active Antardasha within the Mahadasha.
        Antardasha durations are proportional sub-divisions of the Mahadasha.
        """
        try:
            maha_start = datetime.fromisoformat(active_maha["start"])
            maha_end   = datetime.fromisoformat(active_maha["end"])
            maha_duration = (maha_end - maha_start).days

            # Vimshottari sequence and base years
            PLANETS = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
            YEARS   = [7,      20,      6,     10,     7,      18,     16,        19,       17]
            TOTAL   = sum(YEARS)  # 120

            maha_planet = active_maha["lord"]
            if maha_planet not in PLANETS:
                return None

            start_idx = PLANETS.index(maha_planet)
            current = maha_start

            for i in range(9):
                planet = PLANETS[(start_idx + i) % 9]
                planet_years = YEARS[(start_idx + i) % 9]
                # Antardasha duration = (maha_planet_years × sub_years / 120) years
                maha_years = YEARS[start_idx]
                antar_days = int(maha_duration * planet_years / TOTAL)
                antar_end = current + timedelta(days=antar_days)

                antar_start_iso = current.isoformat()
                antar_end_iso = antar_end.isoformat()

                # Compare as naive datetime objects — current/antar_end are naive;
                # query_iso may be TZ-aware so strip tzinfo before comparison.
                query_dt_naive = self._parse_naive(query_iso)
                if current <= query_dt_naive < antar_end:
                    return DashaPeriod(
                        planet=planet,
                        start_date=antar_start_iso,
                        end_date=antar_end_iso,
                        remaining_days=_days_between(antar_start_iso, antar_end_iso, query_iso),
                        is_active=True,
                    )
                current = antar_end

            return None
        except Exception as e:
            logger.warning("[AstrologicalStateBuilder] Antardasha computation failed: %s", e)
            return None

    # Transit computation

    def _build_transit_state(
        self,
        query_dt: datetime,
        lat: float,
        lon: float,
        base_context: Optional[Dict[str, Any]],
    ) -> Tuple[List[TransitState], List[int], List[str]]:
        """
        Compute current transit positions of slow-moving planets.

        Returns:
            (transit_list, triggered_houses, activated_natal_planets)
        """
        transit_list: List[TransitState] = []
        triggered_houses: List[int] = []
        activated_planets: List[str] = []

        try:
            # Use Swiss Ephemeris via panchang for current transits
            _panchang.set_geopos((lon, lat, 0))
            # query_dt may be timezone-aware — panchang needs naive datetime
            query_naive = query_dt.replace(tzinfo=None)
            kalas, events, transit_planets, transit_houses, festivals = _panchang.panchang(
                query_naive, "en", whole_date=False
            )

            # Get natal lagna sign for house calculation
            natal_lagna_sign = 1  # default
            if base_context:
                birth_chart = base_context.get("birth_chart") or {}
                asc = birth_chart.get("ascendant") or {}
                if isinstance(asc, dict):
                    rashi = asc.get("rashi") or {}
                    sign_name = _sign_name(rashi)
                    natal_lagna_sign = _sign_number(sign_name) or 1
            else:
                # FALLBACK: Compute natal lagna directly
                try:
                    # Use the birth_dt we parsed earlier (in self.build)
                    # For simplicity, we just re-run panchang for birth_dt here
                    # though in production base_context will usually be present.
                    _, _, natal_planets_raw, _, _ = _panchang.panchang(self._last_birth_dt, "en", whole_date=False)
                    # index 0 is usually Ascendant/Lagna in many of these tools
                    lagna_long = natal_planets_raw[0].longitude
                    natal_lagna_sign = int(lagna_long / 30) + 1
                except Exception:
                    natal_lagna_sign = 1

            # Get natal planet signs for activation detection
            natal_planets: Dict[str, str] = {}  # planet_name → sign
            if base_context:
                birth_chart = base_context.get("birth_chart") or {}
                for p in birth_chart.get("planets", []):
                    pname = p.get("name") or p.get("planet", "")
                    pname_clean = str(pname).split("(")[0].strip()
                    rashi = p.get("rashi") or {}
                    natal_planets[pname_clean] = _sign_name(rashi) if isinstance(rashi, dict) else ""

            for planet_idx, planet_name in _TRANSIT_PLANETS:
                try:
                    if planet_idx >= len(transit_planets):
                        continue
                    tp = transit_planets[planet_idx]
                    longitude = tp.longitude
                    # Sign from longitude
                    sign_idx_0based = int(longitude / 30)  # 0-based
                    sign_num = sign_idx_0based + 1         # 1-based (1=Aries)
                    degree_in_sign = longitude % 30

                    _SIGN_NAMES = [
                        "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
                        "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"
                    ]
                    current_sign = _SIGN_NAMES[sign_idx_0based] if sign_idx_0based < 12 else "Unknown"

                    # House from natal lagna
                    house_from_lagna = ((sign_num - natal_lagna_sign) % 12) + 1

                    # Retrograde check via panchang retrograde attribute
                    is_retrograde = getattr(tp, "retrograde", False)

                    # Aspects on natal planets (same sign = conjunction, 7th house = opposition)
                    aspected_natal = []
                    for natal_name, natal_sign in natal_planets.items():
                        natal_sign_num = _sign_number(natal_sign)
                        if natal_sign_num == sign_num:
                            aspected_natal.append(natal_name)
                            activated_planets.append(natal_name)
                        # Saturn special aspect: 3rd, 7th, 10th
                        elif planet_name == "Saturn":
                            for aspect_offset in [2, 6, 9]:  # 0-based offsets
                                aspected_sign = ((sign_num - 1 + aspect_offset) % 12) + 1
                                if natal_sign_num == aspected_sign:
                                    aspected_natal.append(natal_name)
                                    activated_planets.append(natal_name)
                        # Jupiter special aspect: 5th, 7th, 9th
                        elif planet_name == "Jupiter":
                            for aspect_offset in [4, 6, 8]:
                                aspected_sign = ((sign_num - 1 + aspect_offset) % 12) + 1
                                if natal_sign_num == aspected_sign:
                                    aspected_natal.append(natal_name)
                                    activated_planets.append(natal_name)
                        # Mars special aspect: 4th, 7th, 8th
                        elif planet_name == "Mars":
                            for aspect_offset in [3, 6, 7]:
                                aspected_sign = ((sign_num - 1 + aspect_offset) % 12) + 1
                                if natal_sign_num == aspected_sign:
                                    aspected_natal.append(natal_name)
                                    activated_planets.append(natal_name)

                    # Transit significance
                    significance = "normal"
                    if planet_name in ("Saturn", "Rahu", "Ketu") and house_from_lagna in [1, 4, 7, 8, 12]:
                        significance = "critical"
                    elif planet_name == "Jupiter" and house_from_lagna in [1, 5, 9, 10]:
                        significance = "major"

                    triggered_houses.append(house_from_lagna)

                    transit_list.append(TransitState(
                        planet=planet_name,
                        current_sign=current_sign,
                        current_degree=round(degree_in_sign, 2),
                        is_retrograde=is_retrograde,
                        house_from_lagna=house_from_lagna,
                        aspects_natal_planets=list(set(aspected_natal)),
                        transit_type=significance,
                    ))
                except Exception as pe:
                    logger.warning(f"[AstrologicalStateBuilder] Transit failed for {planet_name}: {pe}")

        except Exception as e:
            logger.error("[AstrologicalStateBuilder] Full transit computation failed: %s", e, exc_info=True)

        return transit_list, triggered_houses, activated_planets

    # Upcoming transitions

    def _build_upcoming_transitions(
        self,
        birth_dt: datetime,
        query_dt: datetime,
        lat: float = 28.6139,
        lon: float = 77.2090,
        window_days: int = 180,
    ) -> List[UpcomingTransition]:
        """Build upcoming dasha transitions within the 6-month window."""
        transitions: List[UpcomingTransition] = []
        query_iso = query_dt.replace(tzinfo=None).isoformat()
        window_end = query_dt + timedelta(days=window_days)
        window_end_iso = window_end.replace(tzinfo=None).isoformat()

        try:
            _panchang.set_geopos((lon, lat, 0))  # use actual birth coordinates
            kalas, events, planets, houses, festivals = _panchang.panchang(
                birth_dt, "en", whole_date=False
            )
            moon_long = planets[2].longitude
            dashas = _dasha_engine.calculate_vimshottari_dasha(birth_dt, moon_long)

            for d in dashas:
                if not isinstance(d["start"], str):
                    d["start"] = d["start"].isoformat()
                if not isinstance(d["end"], str):
                    d["end"] = d["end"].isoformat()

            for d in dashas:
                if query_iso < d["start"] <= window_end_iso:
                    transitions.append(UpcomingTransition(
                        event_type="dasha_change",
                        planet=d["lord"],
                        description=f"{d['lord']} Mahadasha begins",
                        estimated_date=d["start"],
                        significance="high",
                    ))
                if len(transitions) >= 5:
                    break

        except Exception as e:
            logger.warning("[AstrologicalStateBuilder] Upcoming transitions failed: %s", e)

        return transitions
