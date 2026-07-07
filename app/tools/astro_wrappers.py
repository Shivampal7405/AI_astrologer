"""
app/tools/astro_wrappers.py — Standardized wrappers for raw astrology logic.

Provides a clean Python interface to the calculation engines in app/tools/raw/.
Ensures consistent input parsing and output structure.
"""

import sys
import os
from datetime import datetime
from typing import Dict, Any, List, Optional

# Add the raw tools directory to sys.path to allow relative imports inside raw tools
_RAW_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "raw")
if _RAW_DIR not in sys.path:
    sys.path.insert(0, _RAW_DIR)

# Import raw engines
from app.tools.raw import panchang as p
from app.tools.raw import calculate_dashas as dasha_engine
from app.tools.raw import calculate_aspects as aspect_engine
from app.tools.raw import calculate_ashtakavarga as ashtak_engine
from app.tools.raw import generate_all_charts as chart_engine
from app.tools.raw import display_detailed_positions as pos_engine


from app.tools.astro_context import AstroCalculationContext

def _get_context(input_data: Dict[str, Any], context: Optional[AstroCalculationContext] = None) -> AstroCalculationContext:
    """Helper to ensure context is ready."""
    if context is None:
        context = AstroCalculationContext(input_data)
        context.prepare()
    return context

def get_birth_chart(input_data: Dict[str, Any], context: Optional[AstroCalculationContext] = None) -> Dict[str, Any]:
    """Wraps basic birth chart and detailed positions."""
    ctx = _get_context(input_data, context)
    
    # Transform into a structured list with extra details from pos_engine
    planet_data = []
    nakshatra_lords = [
        "Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter",
        "Saturn", "Mercury", "Ketu", "Venus", "Sun", "Moon", "Mars",
        "Rahu", "Jupiter", "Saturn", "Mercury", "Ketu", "Venus", "Sun",
        "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"
    ]

    for pl in ctx.planets:
        d = pl.to_dict(ctx.lang)

        # Add traditional formatting from pos_engine logic
        sign_idx, deg, m, s, sign_name = pos_engine.longitude_to_sign_position(pl.longitude)
        d["sign_position"] = f"{deg:02d}° {m:02d}' {s:05.2f}\" {sign_name}"
        d["retrograde"] = pl.retrograde
        d["nakshatra_lord"] = nakshatra_lords[pl.nakshatra.index]
        d["longitude"] = float(pl.longitude)

        # Normalize: add canonical "name" key (English only, no Sanskrit)
        raw_planet = d.get("planet", "")
        d["name"] = raw_planet.split(" (")[0].strip() if " (" in raw_planet else raw_planet

        # Alias nakshtra → nakshatra (typo in raw library, kept for compat)
        if "nakshtra" in d and "nakshatra" not in d:
            d["nakshatra"] = d["nakshtra"]

        planet_data.append(d)

    house_data = []
    for i, h in enumerate(ctx.houses):
        d = h.to_dict(ctx.lang) if hasattr(h, 'to_dict') else {"name": str(h)}
        d["house_number"] = i + 1
        house_data.append(d)

    return {
        "planets": planet_data,
        "houses": house_data,
        "ascendant": planet_data[0] if planet_data else None
    }


def get_divisional_charts(input_data: Dict[str, Any], context: Optional[AstroCalculationContext] = None) -> Dict[str, Any]:
    """Calculates all divisional charts (D2, D9, D10, etc.)."""
    try:
        ctx = _get_context(input_data, context)
        
        divisions = [1, 2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27, 30, 40, 45, 60]
        result = {}
        
        for div in divisions:
            div_key = f"D{div}"
            div_data = {}
            for pl in ctx.planets:
                raw_name = pl.planet('en')
                # Normalize "Sun (Surya)" → "Sun" so lookups match _PLANET_ORDER
                name = raw_name.split(" (")[0].strip() if " (" in raw_name else raw_name
                sign_idx, div_deg = chart_engine.calculate_divisional_position(pl.longitude, div)
                sign_name = chart_engine.get_sign_name(sign_idx, ctx.lang)
                deg, m, s = chart_engine.decimal_to_dms(div_deg)

                div_data[name] = {
                    "sign": sign_name,
                    "position": f"{deg:02d}° {m:02d}' {s:05.2f}\"",
                    "sign_index": sign_idx
                }
            result[div_key] = div_data
            
        return {"status": "success", "charts": result}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def get_dashas(input_data: Dict[str, Any], context: Optional[AstroCalculationContext] = None) -> Dict[str, Any]:
    """
    Calculates full Vimshottari Dasha tree:
    - All Mahadashas with all Antardashas nested inside each.
    - For the active Antardasha only: Pratyantardashas → Sookshmas → Pranas.
    - active_now dict: current lord at each of the 5 levels.
    """
    ctx = _get_context(input_data, context)
    moon_long = ctx.planets[2].longitude  # Index 2 is Moon

    now = datetime.now()
    birth_dt = ctx.dt

    raw_dashas = dasha_engine.calculate_vimshottari_dasha(birth_dt, moon_long)

    current_mahadasha: Optional[str] = None
    birth_mahadasha: Optional[str] = None
    active_now: Dict[str, Any] = {}
    vimshottari: List[Dict[str, Any]] = []

    for d in raw_dashas:
        d_start: datetime = d['start']
        d_end: datetime   = d['end']
        is_current = d_start <= now <= d_end
        is_birth   = d_start <= birth_dt <= d_end

        if is_current:
            current_mahadasha = d['lord']
            active_now['mahadasha'] = d['lord']
            active_now['mahadasha_end'] = d_end.isoformat()
        if is_birth:
            birth_mahadasha = d['lord']

        # All 9 antardashas for every mahadasha
        antardashas_raw = dasha_engine.calculate_vimshottari_antardasha(
            d['lord'], d_start, d['years']
        )
        antardashas: List[Dict[str, Any]] = []

        for ad in antardashas_raw:
            ad_start: datetime = ad['start']
            ad_end: datetime   = ad['end']
            ad_is_current = is_current and (ad_start <= now <= ad_end)

            ad_entry: Dict[str, Any] = {
                'lord':   ad['lord'],
                'start':  ad_start.isoformat(),
                'end':    ad_end.isoformat(),
                'years':  round(ad['years'], 4),
                'status': 'current' if ad_is_current else ('past' if ad_end < now else 'future'),
            }

            if ad_is_current:
                active_now['antardasha'] = ad['lord']
                active_now['antardasha_end'] = ad_end.isoformat()

                # Pratyantardashas for the active antardasha
                pad_raw = dasha_engine.calculate_sub_periods(
                    ad['lord'], ad_start, ad['years'], 'Pratyantardasha'
                )
                pratyantardashas: List[Dict[str, Any]] = []

                for pad in pad_raw:
                    pad_start: datetime = pad['start']
                    pad_end: datetime   = pad['end']
                    pad_is_current = pad_start <= now <= pad_end

                    pad_entry: Dict[str, Any] = {
                        'lord':   pad['lord'],
                        'start':  pad_start.isoformat(),
                        'end':    pad_end.isoformat(),
                        'years':  round(pad['years'], 6),
                        'status': 'current' if pad_is_current else ('past' if pad_end < now else 'future'),
                    }

                    if pad_is_current:
                        active_now['pratyantardasha'] = pad['lord']
                        active_now['pratyantardasha_end'] = pad_end.isoformat()

                        # Sookshmas for the active pratyantardasha
                        sook_raw = dasha_engine.calculate_sub_periods(
                            pad['lord'], pad_start, pad['years'], 'Sookshma'
                        )
                        sookshmas: List[Dict[str, Any]] = []

                        for sook in sook_raw:
                            sook_start: datetime = sook['start']
                            sook_end: datetime   = sook['end']
                            sook_is_current = sook_start <= now <= sook_end
                            sook_days = round(sook['years'] * 365.256363, 2)

                            sook_entry: Dict[str, Any] = {
                                'lord':   sook['lord'],
                                'start':  sook_start.isoformat(),
                                'end':    sook_end.isoformat(),
                                'days':   sook_days,
                                'status': 'current' if sook_is_current else ('past' if sook_end < now else 'future'),
                            }

                            if sook_is_current:
                                active_now['sookshma'] = sook['lord']
                                active_now['sookshma_end'] = sook_end.isoformat()

                                # Pranas for the active sookshma
                                prana_raw = dasha_engine.calculate_sub_periods(
                                    sook['lord'], sook_start, sook['years'], 'Prana'
                                )
                                pranas: List[Dict[str, Any]] = []

                                for prana in prana_raw:
                                    prana_start: datetime = prana['start']
                                    prana_end: datetime   = prana['end']
                                    prana_is_current = prana_start <= now <= prana_end
                                    prana_hours = round(prana['years'] * 365.256363 * 24, 2)

                                    prana_entry: Dict[str, Any] = {
                                        'lord':   prana['lord'],
                                        'start':  prana_start.strftime('%Y-%m-%d %H:%M'),
                                        'end':    prana_end.strftime('%Y-%m-%d %H:%M'),
                                        'hours':  prana_hours,
                                        'status': 'current' if prana_is_current else ('past' if prana_end < now else 'future'),
                                    }
                                    if prana_is_current:
                                        active_now['prana'] = prana['lord']
                                        active_now['prana_end'] = prana_end.strftime('%Y-%m-%d %H:%M')
                                    pranas.append(prana_entry)

                                sook_entry['pranas'] = pranas

                            sookshmas.append(sook_entry)

                        pad_entry['sookshmas'] = sookshmas

                    pratyantardashas.append(pad_entry)

                ad_entry['pratyantardashas'] = pratyantardashas

            antardashas.append(ad_entry)

        vimshottari.append({
            'lord':        d['lord'],
            'start':       d_start.isoformat(),
            'end':         d_end.isoformat(),
            'years':       round(d['years'], 4),
            'status':      'current' if is_current else ('past' if d_end < now else 'future'),
            'antardashas': antardashas,
        })

    return {
        'vimshottari':       vimshottari,
        'current_mahadasha': current_mahadasha,
        'birth_mahadasha':   birth_mahadasha,
        'active_now':        active_now,
    }


def get_aspects(input_data: Dict[str, Any], context: Optional[AstroCalculationContext] = None) -> Dict[str, Any]:
    """Calculates planetary aspects (Drishti)."""
    try:
        ctx = _get_context(input_data, context)
        
        # Call correct raw engine function
        aspects = aspect_engine.calculate_all_aspects(ctx.planets, mode='simple')
        return {"status": "success", "aspects": aspects}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def get_ashtakavarga(input_data: Dict[str, Any], context: Optional[AstroCalculationContext] = None) -> Dict[str, Any]:
    """Calculates Ashtakavarga scores."""
    try:
        ctx = _get_context(input_data, context)
        
        # Build planet_positions mapping required by Ashtakavarga engine
        lagna_sign = ashtak_engine.get_sign_from_longitude(ctx.planets[0].longitude)
        # Build name → longitude map to avoid fragile index assumptions
        _name_to_lon = {}
        for _pl in ctx.planets:
            _raw = _pl.planet('en')
            _n = _raw.split(" (")[0].strip() if " (" in _raw else _raw
            _name_to_lon[_n] = _pl.longitude
        _ashtak_planets = ['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn']
        planet_positions = {
            n: ashtak_engine.get_sign_from_longitude(_name_to_lon[n])
            for n in _ashtak_planets if n in _name_to_lon
        }
        
        scores = ashtak_engine.calculate_sarvashtakavarga(planet_positions, lagna_sign)
        return {"status": "success", "scores": scores}
    except Exception as e:
        return {"status": "error", "message": str(e)}


def get_panchang(input_data: Dict[str, Any], context: Optional[AstroCalculationContext] = None) -> Dict[str, Any]:
    """Calculates daily panchang elements."""
    ctx = _get_context(input_data, context)
    
    return {
        "elements": [k.to_dict(ctx.lang) for k in ctx.kalas],
        "events": [e.to_dict(ctx.lang) for e in ctx.events],
        "festivals": [f.to_dict(ctx.lang) for f in ctx.festivals]
    }
