"""
app/core/temporal_context.py — Deterministic temporal grounding for every LLM call.

Astrology is fundamentally time-dependent. The LLM MUST NEVER guess the current date.
This module provides backend-computed (not LLM-generated) temporal state that is
injected as a mandatory system message into every consultation.

Rule: call get_temporal_block() once per request, inject as first system message
after the agent's base system prompt.
"""

from datetime import datetime
def get_temporal_block() -> str:
    """
    Formatted string of current temporal state for LLM system-message injection.
    Called fresh on every request — always reflects real system time.

    This is the authoritative date source. The LLM MUST use this, never its
    training cutoff, never a guessed year.
    """
    now = datetime.now()

    # Compute upcoming month names for prediction windows
    months_ahead = []
    for delta in range(1, 4):
        m = (now.month - 1 + delta) % 12 + 1
        y = now.year + ((now.month - 1 + delta) // 12)
        months_ahead.append(datetime(y, m, 1).strftime("%B %Y"))

    return (
        "[CURRENT DATE & TIME — AUTHORITATIVE SYSTEM TIME]\n"
        f"Today    : {now.strftime('%A, %d %B %Y')}\n"
        f"Month    : {now.strftime('%B %Y')}  (Month {now.month} of {now.year})\n"
        f"Time     : {now.strftime('%I:%M %p')} (system local)\n"
        f"Upcoming : {' | '.join(months_ahead)}\n"
        "\n"
        "MANDATORY RULES FOR ALL TIME-BASED RESPONSES:\n"
        "1. Use the date above for ALL timing: transits, dashas, predictions, "
        "opportunity windows.\n"
        "2. NEVER use your training cutoff as 'today'. NEVER hallucinate years "
        "like 2023 or 2024 if the current year is different.\n"
        "3. When asked 'what is today's date?' — answer from this block, verbatim.\n"
        "4. All 'next 3 months', 'upcoming', 'current' references must be "
        "calculated relative to the date shown above.\n"
        "[END TEMPORAL CONTEXT]"
    )
