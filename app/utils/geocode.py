"""
app/utils/geocode.py — Async geocoding via Nominatim (OpenStreetMap).

Uses a module-level shared httpx.AsyncClient connection pool so we don't
open a new TCP connection on every request.  The pool is initialised lazily
and closed by the FastAPI lifespan shutdown hook via ``close_geocode_client()``.
"""

import httpx
import logging
from typing import Optional, Tuple

logger = logging.getLogger("kundali.geocode")

_NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
_HEADERS = {"User-Agent": "KundaliIntelligence/1.0 (support@kundali.ai)"}

# Shared connection pool — reused across all requests in the process.
_http_client: Optional[httpx.AsyncClient] = None


def _get_client() -> httpx.AsyncClient:
    """Return (or lazily create) the shared async HTTP client."""
    global _http_client
    if _http_client is None or _http_client.is_closed:
        _http_client = httpx.AsyncClient(
            timeout=10.0,
            headers=_HEADERS,
            limits=httpx.Limits(max_connections=10, max_keepalive_connections=5),
        )
    return _http_client


async def close_geocode_client() -> None:
    """Close the shared client. Called from the FastAPI lifespan shutdown hook."""
    global _http_client
    if _http_client and not _http_client.is_closed:
        await _http_client.aclose()
        _http_client = None
        logger.info("Geocode HTTP client closed.")


async def geocode_place(place_name: str) -> Optional[Tuple[float, float]]:
    """
    Resolve a place name (e.g. "Noida", "Delhi, India") into (latitude, longitude).
    Returns None if the place cannot be found or an error occurs.
    """
    if not place_name or not place_name.strip():
        return None
    try:
        client = _get_client()
        resp = await client.get(
            _NOMINATIM_URL,
            params={"q": place_name.strip(), "format": "json", "limit": 1},
        )
        resp.raise_for_status()
        data = resp.json()
        if data:
            lat = float(data[0]["lat"])
            lon = float(data[0]["lon"])
            logger.debug("[GEOCODE] '%s' → lat=%.4f, lon=%.4f", place_name, lat, lon)
            return lat, lon
    except Exception as e:
        logger.error("[GEOCODE] Error resolving '%s': %s", place_name, e)
    return None
