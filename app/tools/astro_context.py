import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
from app.tools.raw import panchang as p

logger = logging.getLogger("kundali.astro_context")

class AstroCalculationContext:
    """
    Centralized container for shared astrological calculations.
    Ensures Swiss Ephemeris and Panchang logic are executed exactly ONCE 
    per request, shared across all tools.
    """
    
    def __init__(self, input_data: Dict[str, Any]):
        self.input_data = input_data
        self.dob = input_data.get("dob")
        self.tob = input_data.get("tob", "00:00")
        self.lat = float(input_data.get("lat", 0.0))
        self.lon = float(input_data.get("lon", 0.0))
        self.lang = input_data.get("lang", "en")
        
        # Core calculation outputs
        self.dt: Optional[datetime] = None
        self.planets: List[Any] = []
        self.houses: List[Any] = []
        self.kalas: List[Any] = []
        self.events: List[Any] = []
        self.festivals: List[Any] = []
        
        self._is_prepared = False

    def prepare(self):
        """Perform the heavy lifting ONCE."""
        if self._is_prepared:
            return
        
        import time
        start = time.perf_counter()
        
        # 1. Parse datetime
        self.dt = self._parse_dt()
        
        # 2. Set geo position (Shared state in panchang module)
        p.set_geopos((self.lon, self.lat, 0))
        
        # 3. Single Panchang call for all data
        logger.info("[AstroContext] Starting central calculation for %s %s...", self.dob, self.tob)
        self.kalas, self.events, self.planets, self.houses, self.festivals = p.panchang(
            self.dt, self.lang, whole_date=False
        )
        
        elapsed = (time.perf_counter() - start) * 1000
        logger.info("[AstroContext] Central calculation complete in %.2fms", elapsed)
        self._is_prepared = True

    def _parse_dt(self) -> datetime:
        formats = ["%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"]
        for fmt in formats:
            try:
                date_obj = datetime.strptime(self.dob, fmt)
                time_obj = datetime.strptime(self.tob, "%H:%M").time()
                return datetime.combine(date_obj, time_obj)
            except ValueError:
                continue
        raise ValueError(f"Invalid date/time format: {self.dob} {self.tob}")
