"""app/config — astrologer personas and system configuration."""
from app.config.astrologers_config import ASTROLOGERS, get_astrologer
from app.config.settings import settings

__all__ = ["ASTROLOGERS", "get_astrologer", "settings"]
