"""
app/db/models.py — SQLAlchemy async-compatible persistence models.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Session(Base):
    __tablename__ = "sessions"

    session_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    user_name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    agent_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    state: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON text
    chart_ready: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    __table_args__ = (Index("ix_sessions_session_id", "session_id"),)


class Message(Base):
    __tablename__ = "messages"

    message_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    session_id: Mapped[str] = mapped_column(String(128), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    agent_id: Mapped[str] = mapped_column(String(128), default="system")
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )

    __table_args__ = (
        Index("ix_messages_session_id", "session_id"),
        Index("ix_messages_timestamp", "timestamp"),
    )


class MemoryProfile(Base):
    __tablename__ = "memory_profiles"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    session_id: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    preferred_language: Mapped[str] = mapped_column(String(16), default="en")
    preferred_agent: Mapped[str | None] = mapped_column(String(128), nullable=True)
    total_consultations: Mapped[int] = mapped_column(Integer, default=0)

    # JSONB for flexible intelligence storage
    repeated_concerns: Mapped[list] = mapped_column(JSONB, default=list)
    topics_explored: Mapped[list] = mapped_column(JSONB, default=list)
    emotional_patterns: Mapped[list] = mapped_column(JSONB, default=list)
    life_events: Mapped[list] = mapped_column(JSONB, default=list)
    agent_interaction_counts: Mapped[dict] = mapped_column(JSONB, default=dict)

    personality_summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    last_consultation: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    __table_args__ = (Index("ix_memory_profiles_session_id", "session_id"),)
