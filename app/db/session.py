"""
app/db/session.py — Async PostgreSQL connection layer.
"""

import logging

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings

logger = logging.getLogger("kundali.db.session")

_engine = None
_AsyncSessionLocal = None


def _get_engine():
    global _engine
    if _engine is None and settings.DATABASE_URL:
        _engine = create_async_engine(
            settings.DATABASE_URL,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=10,
            echo=False,
        )
    return _engine


def get_session_factory() -> async_sessionmaker | None:
    global _AsyncSessionLocal
    engine = _get_engine()
    if engine is None:
        return None
    if _AsyncSessionLocal is None:
        _AsyncSessionLocal = async_sessionmaker(
            bind=engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
            autocommit=False,
        )
    return _AsyncSessionLocal


async def dispose_engine() -> None:
    global _engine, _AsyncSessionLocal
    if _engine:
        await _engine.dispose()
        _engine = None
        _AsyncSessionLocal = None
        logger.info("[DB] Engine disposed.")
