"""
app/memory/__init__.py — Unified Memory Module.
Merges 9 legacy files into 3 core modules:
  - storage.py: Data models and persistence
  - processors.py: Extraction, windowing, and summarization
  - manager.py: High-level orchestration and formatting
"""

# Re-export from storage.py
from app.memory.storage import (
    ChatHistoryStore,
    LongTermMemoryStore,
    UserMemoryProfile,
    LifeEvent,
    EmotionalPattern
)

# Re-export from processors.py
from app.memory.processors import (
    RecentMemoryWindow,
    ProfileSummaryBuilder,
    MemoryExtractor,
    _build_astro_state_block
)

# Re-export from manager.py
from app.memory.manager import (
    MemoryManager,
    MemoryContext,
    MemoryContextBuilder,
    format_as_messages
)

__all__ = [
    "ChatHistoryStore",
    "LongTermMemoryStore",
    "UserMemoryProfile",
    "LifeEvent",
    "EmotionalPattern",
    "RecentMemoryWindow",
    "ProfileSummaryBuilder",
    "MemoryExtractor",
    "_build_astro_state_block",
    "MemoryManager",
    "MemoryContext",
    "MemoryContextBuilder",
    "format_as_messages",
]
