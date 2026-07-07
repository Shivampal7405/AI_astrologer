"""
app/config/settings.py — Global system settings and environment variables.
"""

import os
from pydantic_settings import BaseSettings
from pydantic import Field, AliasChoices

_ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class Settings(BaseSettings):
    """
    System settings loaded from environment variables.
    pydantic-settings reads from .env automatically and validates types.
    """

    OPENAI_API_KEY: str = Field(default="", validation_alias=AliasChoices("OPENAI_API_KEY", "OPEN_AI_API_KEY"), description="OpenAI API key")
    # Configured to prefer OPENAI_API_KEY (the new key) over OPEN_AI_API_KEY
    ENVIRONMENT: str = Field(default="development", description="Runtime environment")

    # API key auth — set API_KEY in .env to enable. Empty = auth disabled (dev mode).
    API_KEY: str = Field(default="", description="X-API-KEY header value; empty = no auth")

    # Astrology API settings (if needed)
    VEDIC_ASTRO_API_KEY: str = Field(default="", description="Vedic Astro API key")

    # Redis — optional; if empty, app falls back to file-based storage
    REDIS_URL: str = Field(default="", description="Redis URL e.g. redis://localhost:6379/0")

    # Database — PostgreSQL primary, file fallback when unavailable
    DATABASE_URL: str = Field(
        default="",
        description="Async PostgreSQL URL e.g. postgresql+asyncpg://user:pass@host:5432/db",
    )
    DB_FALLBACK_TO_LOCAL: bool = Field(
        default=True,
        description="Fall back to local JSON storage when PostgreSQL is unavailable",
    )

    # Session / memory TTLs (seconds)
    SESSION_TTL: int = Field(default=86400,    description="Session state TTL: 24 h")
    CHAT_TTL: int    = Field(default=604800,   description="Chat history TTL: 7 days")
    LTM_TTL: int     = Field(default=2592000,  description="Long-term memory TTL: 30 days")
    CONTEXT_TTL: int = Field(default=86400,    description="Chart context TTL: 24 h")

    # System path settings — all configurable via env vars
    BASE_DIR: str          = Field(default=_ROOT_DIR)
    DATA_DIR: str          = Field(default=os.path.join(_ROOT_DIR, "data"))
    CONTEXT_DIR: str       = Field(default=os.path.join(_ROOT_DIR, "data", "contexts"))
    LOG_DIR: str           = Field(default=os.path.join(_ROOT_DIR, "logs"),                      description="Directory where log files are written")
    LOG_FILE: str          = Field(default="kundali.log",                                        description="Main application log filename (inside LOG_DIR)")
    ERROR_LOG_FILE: str    = Field(default="error.log",                                          description="Error-only log filename (inside LOG_DIR)")
    CHAT_HISTORY_DIR: str  = Field(default=os.path.join(_ROOT_DIR, "data", "chat_history"),      description="Chat history JSON fallback directory")
    SESSION_DIR: str       = Field(default=os.path.join(_ROOT_DIR, "data", "session_contexts"),  description="Session state JSON fallback directory")
    LTM_DIR: str           = Field(default=os.path.join(_ROOT_DIR, "data", "long_term_memory"),  description="Long-term memory JSON fallback directory")

    model_config = {
        "env_file": (os.path.join(_ROOT_DIR, ".env"), os.path.join(os.path.dirname(_ROOT_DIR), ".env")),
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


# Singleton instance for easy import
settings = Settings()
