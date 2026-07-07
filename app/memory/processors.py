"""
app/memory/processors.py — Memory processing and transformation layer.
Merges: recent_memory_window.py, profile_summary_builder.py, memory_extractor.py
"""

import re
import logging
from typing import List, Dict, Optional, Any
from datetime import datetime, timezone

from app.memory.storage import (
    ChatHistoryStore, UserMemoryProfile, LifeEvent, EmotionalPattern
)
from app.schemas.astrological_state import AstrologicalState

logger = logging.getLogger("kundali.memory.processors")

# 1. Recent Memory Window (from recent_memory_window.py)

_DEFAULT_WINDOW = 8

class RecentMemoryWindow:
    """Sliding window over the ChatHistoryStore."""
    def __init__(
        self,
        store: ChatHistoryStore,
        session_id: str,
        window_size: int = _DEFAULT_WINDOW,
    ):
        self._store       = store
        self._session_id  = session_id
        self._window_size = window_size
        self._raw: Optional[List[Dict]] = None

    def load(self) -> "RecentMemoryWindow":
        self._raw = self._store.load_history(self._session_id)
        return self

    def as_messages(self) -> List[Dict[str, str]]:
        return self._recent_raw()

    def as_prompt_block(self) -> str:
        messages = self._recent_raw()
        if not messages:
            return ""
        lines = ["[CONVERSATION HISTORY]"]
        for msg in messages:
            role = "User" if msg["role"] == "user" else "Astrologer"
            lines.append(f"{role}: {msg['content']}")
        lines.append("[END HISTORY]")
        return "\n".join(lines)

    def turn_count(self) -> int:
        return len(self._recent_raw())

    def is_empty(self) -> bool:
        return self.turn_count() == 0

    def _recent_raw(self) -> List[Dict[str, str]]:
        if self._raw is None:
            self._raw = self._store.load_history(self._session_id)
        max_messages = self._window_size * 2
        return self._raw[-max_messages:] if len(self._raw) > max_messages else list(self._raw)

# 2. Profile Summary Builder (from profile_summary_builder.py)

def _detect_topic_from_query(text: str) -> Optional[str]:
    """Return the dominant topic keyword in text, or None if ambiguous."""
    if not text:
        return None
    lower = text.lower()
    hits = {t: sum(1 for kw in kws if kw in lower) for t, kws in _TOPIC_KEYWORDS.items()}
    best_topic, best_count = max(hits.items(), key=lambda x: x[1])
    return best_topic if best_count >= 2 else None


class ProfileSummaryBuilder:
    """Converts UserMemoryProfile → compact prompt-injection string."""

    def build(self, profile: Optional[UserMemoryProfile], topic_hint: Optional[str] = None) -> str:
        if not profile or profile.total_consultations == 0:
            return ""
        lines = ["[USER PROFILE]"]
        if profile.name:
            lines.append(f"Name: {profile.name}")
        if profile.preferred_language and profile.preferred_language != "en":
            lines.append(f"Preferred Language: {profile.preferred_language}")
        if profile.preferred_agent:
            lines.append(f"Preferred Astrologer: {profile.preferred_agent}")
        lines.append(f"Total Consultations: {profile.total_consultations}")

        # Topic-aware filtering: if a clear topic is detected, surface only matching concerns
        if topic_hint and profile.repeated_concerns:
            relevant = [c for c in profile.repeated_concerns if c == topic_hint or topic_hint in c]
            concerns_to_show = relevant[:3] if relevant else profile.repeated_concerns[:3]
        else:
            concerns_to_show = profile.repeated_concerns[:5]
        if concerns_to_show:
            lines.append(f"Recurring Concerns: {', '.join(concerns_to_show)}")

        if profile.topics_explored:
            seen: set = set()
            unique_topics = []
            for t in profile.topics_explored:
                if t not in seen:
                    seen.add(t)
                    unique_topics.append(t)
            # Promote topic_hint to first position so the model notices it
            if topic_hint and topic_hint in seen:
                unique_topics = [topic_hint] + [t for t in unique_topics if t != topic_hint]
            lines.append(f"Topics Explored: {', '.join(unique_topics[:8])}")

        if profile.life_events:
            # Filter life events to topic-relevant ones first
            if topic_hint:
                relevant_events = [e for e in profile.life_events if topic_hint in e.event_type]
                events_to_show = relevant_events[:2] or profile.life_events[:2]
            else:
                events_to_show = profile.life_events[:3]
            events = ", ".join(e.event_type for e in events_to_show)
            lines.append(f"Life Events Mentioned: {events}")

        high_freq = [p for p in profile.emotional_patterns if p.frequency >= 2]
        if high_freq:
            if topic_hint:
                relevant_patterns = [p for p in high_freq if topic_hint in p.theme]
                patterns_to_show = relevant_patterns[:2] or high_freq[:2]
            else:
                patterns_to_show = high_freq[:3]
            lines.append(f"Emotional Patterns: {', '.join(p.theme for p in patterns_to_show)}")

        lines.append("[END PROFILE]")
        return "\n".join(lines) if len(lines) > 2 else ""

    def build_for_onboarding(self, name: Optional[str], lang: str = "hi") -> str:
        if not name: return ""
        return f"[USER PROFILE]\nName: {name}\nPreferred Language: {lang}\n[END PROFILE]"

# 3. Memory Extractor (from memory_extractor.py)

_TOPIC_KEYWORDS = {
    "career": ["job", "career", "work", "business", "promotion", "salary", "naukri", "kaam", "startup", "office", "profession", "success", "achievement"],
    "marriage": ["marriage", "married", "shaadi", "wedding", "spouse", "husband", "wife", "partner", "relationship", "love", "divorce", "rishta", "vivah"],
    "health": ["health", "illness", "disease", "doctor", "hospital", "pain", "surgery", "swasthya", "sehat", "bimari", "treatment"],
    "finance": ["money", "finance", "loan", "debt", "investment", "property", "paisa", "financial", "wealth", "income", "savings"],
    "spirituality": ["spiritual", "meditation", "karma", "dharma", "moksha", "mantra", "pooja", "puja", "temple", "soul", "deity", "adhyatm"],
    "family": ["family", "parents", "mother", "father", "children", "son", "daughter", "brother", "sister", "parivaar", "ghar", "home"],
    "education": ["study", "education", "exam", "college", "university", "degree", "padhai", "school", "scholarship"],
    "travel": ["travel", "abroad", "foreign", "visa", "move", "relocation", "yatra", "videsh", "settle"],
}

_LIFE_EVENT_PATTERNS = {
    r"(got|new|changed|switch).*(job|work|career|naukri)": "job_change",
    r"(married|wedding|shaadi|engaged)": "marriage",
    r"(pregnant|baby|child|born|son|daughter)": "new_child",
    r"(divorce|separated|broke up|breakup)": "relationship_end",
    r"(surgery|hospital|diagnosed|illness|accident)": "health_event",
    r"(moved|relocated|migrated|abroad|settled)": "relocation",
    r"(died|death|passed away|lost)": "bereavement",
    r"(started|launched|founded|business|startup)": "entrepreneurship",
}

_EMOTIONAL_PATTERNS = {
    r"(worried|scared|afraid|fear|tension|dar|chinta)": "anxiety_about_future",
    r"(lonely|alone|nobody|isolated|akela)": "loneliness",
    r"(stuck|no progress|same place|standstill|ruk)": "stagnation_feeling",
    r"(confused|don't know|unsure|unclear|samajh)": "decision_uncertainty",
    r"(relationship|love|partner|spouse).*(problem|issue|fight|argue)": "relationship_insecurity",
    r"(money|finance|loan|debt).*(problem|worried|tension)": "financial_stress",
    r"(family|parents|mother|father).*(problem|pressure|fight)": "family_conflict",
}

class MemoryExtractor:
    """Deterministic, LLM-free memory extraction engine."""
    def extract_and_update(self, profile: UserMemoryProfile, user_message: str, agent_response: str, agent_id: str, reasoning_trace: Optional[Any] = None) -> UserMemoryProfile:
        full_text = f"{user_message} {agent_response}".lower()
        profile.total_consultations += 1
        profile.last_consultation = datetime.now(timezone.utc).isoformat()
        profile.last_updated = datetime.now(timezone.utc).isoformat()
        self._update_agent_preference(profile, agent_id)
        topics = self._extract_topics(full_text)
        for topic in topics:
            if topic not in profile.topics_explored:
                profile.topics_explored.append(topic)
            self._update_repeated_concern(profile, topic)
        events = self._extract_life_events(user_message)
        for event in events:
            if event.event_type not in [e.event_type for e in profile.life_events]:
                profile.life_events.append(event)
        patterns = self._extract_emotional_patterns(user_message)
        for pattern in patterns:
            self._update_emotional_pattern(profile, pattern)
        lang = self._detect_language(user_message)
        if lang: profile.preferred_language = lang
        if reasoning_trace: self._extract_from_trace(profile, reasoning_trace)
        return profile

    def _extract_topics(self, text: str) -> List[str]:
        return [t for t, kws in _TOPIC_KEYWORDS.items() if any(kw in text for kw in kws)]

    def _update_repeated_concern(self, profile: UserMemoryProfile, topic: str) -> None:
        # topics_explored is de-duplicated, so we use total_consultations as a proxy:
        # if the topic appears in topics_explored AND we've had more than one consultation,
        # it's a repeated concern worth tracking.
        if topic in profile.topics_explored and profile.total_consultations >= 2 and topic not in profile.repeated_concerns:
            profile.repeated_concerns.append(topic)

    def _extract_life_events(self, text: str) -> List[LifeEvent]:
        events = []
        for pattern, etype in _LIFE_EVENT_PATTERNS.items():
            match = re.search(pattern, text.lower())
            if match:
                snippet = text.lower()[max(0, match.start()-20):match.end()+40].strip()
                events.append(LifeEvent(event_type=etype, description=snippet[:120]))
        return events

    def _extract_emotional_patterns(self, text: str) -> List[str]:
        return [theme for pat, theme in _EMOTIONAL_PATTERNS.items() if re.search(pat, text.lower())]

    def _update_emotional_pattern(self, profile: UserMemoryProfile, theme: str) -> None:
        for ep in profile.emotional_patterns:
            if ep.theme == theme:
                ep.frequency += 1
                ep.last_seen = datetime.now(timezone.utc).isoformat()
                return
        profile.emotional_patterns.append(EmotionalPattern(theme=theme))

    def _update_agent_preference(self, profile: UserMemoryProfile, agent_id: str) -> None:
        counts = profile.agent_interaction_counts
        counts[agent_id] = counts.get(agent_id, 0) + 1
        profile.preferred_agent = max(counts, key=counts.get)

    def _detect_language(self, text: str) -> Optional[str]:
        if re.search(r'[\u0900-\u097F]', text): return "hi"
        hindi_markers = ["kya", "mera", "aapka", "hain", "nahi", "toh", "aur", "kab", "kaisa"]
        if sum(1 for m in hindi_markers if f" {m} " in f" {text.lower()} ") >= 2: return "hi"
        return None

    def _extract_from_trace(self, profile: UserMemoryProfile, trace) -> None:
        if hasattr(trace, "reasoning_steps"):
            for step in trace.reasoning_steps:
                s_lower = step.lower()
                for topic, kws in _TOPIC_KEYWORDS.items():
                    if any(kw in s_lower for kw in kws) and topic not in profile.topics_explored:
                        profile.topics_explored.append(topic)

_ORDINAL_TO_NUM: Dict[str, int] = {
    "first": 1, "second": 2, "third": 3, "fourth": 4,
    "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8,
    "ninth": 9, "tenth": 10, "eleventh": 11, "twelfth": 12,
}


def _house_str_to_num(house_str: str) -> str:
    """'Eleventh House (Labh Bhava)' → '11'"""
    s = house_str.lower()
    for word, num in _ORDINAL_TO_NUM.items():
        if s.startswith(word):
            return str(num)
    return "?"


def _build_chart_data_block(chart_context: Dict[str, Any]) -> str:
    """
    Compact full birth chart block injected into every LLM call.
    Gives the model all planet positions, houses, and nakshatra data
    so it can answer specific chart questions accurately.
    """
    birth_chart = chart_context.get("birth_chart") or {}
    planets     = birth_chart.get("planets") or []
    houses      = birth_chart.get("houses") or []

    if not planets:
        return ""

    lines = ["[BIRTH CHART — COMPLETE PLANETARY DATA]"]

    lines.append("Planets (Sign | House | Nakshatra | Status):")
    for p in planets:
        name      = p.get("name") or p.get("planet", "?")
        rashi_raw = (p.get("rashi") or {}).get("name", "?")
        sign      = rashi_raw.split(" (")[0].strip() if "(" in rashi_raw else rashi_raw
        nak_raw   = (p.get("nakshatra") or p.get("nakshtra") or {}).get("name", "?")
        nak       = nak_raw.split(" (")[0].strip() if "(" in nak_raw else nak_raw
        house_num = _house_str_to_num(p.get("house", ""))
        retro     = " [Retrograde]" if p.get("retrograde") else ""
        lines.append(f"  {name}: {sign} | H{house_num} | {nak}{retro}")

    if houses:
        lines.append("Houses (Sign > Occupants):")
        parts: List[str] = []
        for h in sorted(houses, key=lambda x: x.get("house_number", 0)):
            num     = h.get("house_number", "?")
            sign    = h.get("rashi_short") or "?"
            occ     = h.get("planets_short") or []
            occ_str = ", ".join(occ) if occ else "—"
            parts.append(f"H{num}({sign}): {occ_str}")
        for i in range(0, len(parts), 3):
            lines.append("  " + " | ".join(parts[i:i+3]))

    lines.append("[END BIRTH CHART DATA]")
    return "\n".join(lines)


def _build_aspects_block(chart_context: Dict[str, Any]) -> str:
    """
    Compact Vedic aspects (Drishti) block — which planets cast aspect on which.
    Shows only planets that have at least one aspect relationship.
    """
    aspects_data = (chart_context.get("aspects") or {}).get("aspects") or {}
    if not aspects_data:
        return ""

    # Normalize for case-insensitive fallback (raw engine may return lowercase keys)
    aspects_lower = {k.lower(): v for k, v in aspects_data.items()}

    lines = ["[PLANETARY ASPECTS (DRISHTI) — Natal Chart]"]
    for planet in ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]:
        aspect_list = aspects_data.get(planet) or aspects_lower.get(planet.lower()) or []
        if not aspect_list:
            continue
        targets = ", ".join(
            f"{a['aspected_planet']}(H{a['house_distance']})"
            for a in aspect_list
        )
        lines.append(f"  {planet} > {targets}")

    if len(lines) == 1:
        return ""
    lines.append("[END ASPECTS]")
    return "\n".join(lines)


def _build_ashtakavarga_block(chart_context: Dict[str, Any]) -> str:
    """
    Sarvashtakavarga (SAV) scores per house — overall house strength.
    Max possible is ~56. 30+ = strong, 22- = weak.
    """
    scores = (chart_context.get("ashtakavarga") or {}).get("scores") or {}
    if not scores:
        return ""

    lines = ["[ASHTAKAVARGA — Sarvashtakavarga House Scores (max ~56)]"]
    parts: List[str] = []
    for h in range(1, 13):
        pts = scores.get(h, scores.get(str(h), "?"))
        tag = ""
        if isinstance(pts, int):
            tag = "+" if pts >= 30 else ("-" if pts <= 22 else "")
        parts.append(f"H{h}:{pts}{tag}")
    for i in range(0, len(parts), 6):
        lines.append("  " + "  ".join(parts[i : i + 6]))
    lines.append("[END ASHTAKAVARGA]")
    return "\n".join(lines)


def _build_divisional_summary_block(chart_context: Dict[str, Any]) -> str:
    """
    D9 (Navamsa) and D10 (Dasamsa) planet placements — full per-planet listing.
    D9 = soul/spouse/dharma; D10 = career/public life.
    """
    div_raw = chart_context.get("divisional_charts") or {}
    # Handle both wrapped {"charts": {"D1": ...}} and already-unwrapped {"D1": ...} forms.
    charts = div_raw.get("charts") or div_raw
    if not charts or not any(k.startswith("D") for k in charts):
        return ""

    _PLANET_ORDER = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
    lines = ["[DIVISIONAL CHARTS — Key Vargas]"]

    for chart_key, label in [("D9", "Navamsa/Marriage-Soul"), ("D10", "Dasamsa/Career")]:
        chart = charts.get(chart_key) or {}
        if not chart:
            continue

        # Try both exact and case-insensitive key match to be resilient to name variants
        chart_lower = {k.lower(): v for k, v in chart.items()}

        lines.append(f"  {chart_key} ({label}):")
        for planet in _PLANET_ORDER:
            entry = chart.get(planet) or chart_lower.get(planet.lower()) or {}
            sign = entry.get("sign", "?") if entry else "?"
            pos  = entry.get("position", "") if entry else ""
            pos_str = f" at {pos}" if pos else ""
            lines.append(f"    {planet}: {sign}{pos_str}")

    if len(lines) == 1:
        return ""
    lines.append("[END DIVISIONAL CHARTS]")
    return "\n".join(lines)


def _build_panchang_block(chart_context: Dict[str, Any]) -> str:
    """
    Key Panchang elements injected into the LLM — tithi, nakshatra, yoga,
    karana, muhurtas. Helps answer muhurta questions and day-specific timing.
    """
    panchang = chart_context.get("panchang") or {}
    elements = panchang.get("elements") or []
    events   = panchang.get("events") or []

    if not elements:
        return ""

    # Categories we care about, in display order
    _KEY_CHAKRAS = [
        ("Tithi",              "Tithi"),
        ("Day (Var)",          "Var"),
        ("Nakshatra",          "Nakshatra"),
        ("Yoga",               "Yoga"),
        ("Karana",             "Karana"),
        ("Fortnight (Paksha)", "Paksha"),
        ("Amanta Month",       "Month"),
        ("Season (Ritu)",      "Ritu"),
        ("Rahu Kala",          "Rahu Kala"),
        ("Abhijit Muhurta",    "Abhijit Muhurta"),
    ]

    # First-occurrence lookup by kalChakra label
    chakra_map: Dict[str, str] = {}
    chakra_time: Dict[str, str] = {}
    for elem in elements:
        ck   = elem.get("kalChakra", "")
        name = elem.get("name", "")
        if ck and name and ck not in chakra_map:
            chakra_map[ck] = name
            end_t = elem.get("end", "")
            if end_t:
                chakra_time[ck] = end_t[:16]

    lines = ["[PANCHANG — Lunar Calendar (at time of birth)"]
    parts: List[str] = []
    for chakra, label in _KEY_CHAKRAS:
        val = chakra_map.get(chakra, "")
        if val:
            end_t = chakra_time.get(chakra, "")
            suffix = f" (till {end_t})" if end_t and chakra in ("Tithi", "Nakshatra", "Yoga", "Rahu Kala", "Abhijit Muhurta") else ""
            parts.append(f"{label}: {val}{suffix}")

    for i in range(0, len(parts), 3):
        lines.append("  " + " | ".join(parts[i : i + 3]))

    # Key events: sunrise, sunset, next purnima/amavasya
    if events:
        ev_map = {
            e.get("name", ""): (e.get("time") or "")[:16]
            for e in events
            if e.get("name") and e.get("time")
        }
        sunrise  = ev_map.get("Sun Rise", "")
        sunset   = ev_map.get("Sun Set", "")
        next_pur = ev_map.get("Next Purnima", "")[:10]
        next_ama = ev_map.get("Next Amavasya", "")[:10]
        if sunrise:
            lines.append(f"  Sunrise: {sunrise} | Sunset: {sunset}")
        if next_pur:
            lines.append(f"  Next Purnima: {next_pur} | Next Amavasya: {next_ama}")

    if len(lines) == 1:
        return ""
    lines.append("[END PANCHANG]")
    return "\n".join(lines)


def _build_astro_state_block(s: Optional[AstrologicalState], dasha_active_now: Optional[Dict[str, Any]] = None) -> str:
    """Format the dynamic astrological state (transits/dashas) for the prompt."""
    if not s: return ""
    lines = ["[ASTROLOGICAL STATE]"]

    if hasattr(s, "dasha") and s.dasha:
        md = s.dasha.mahadasha
        ad = getattr(s.dasha, "antardasha", None)
        if dasha_active_now:
            # Full 5-level precision from active_now chain
            chain_parts = []
            for level, label in [
                ("mahadasha", "MD"), ("antardasha", "AD"),
                ("pratyantardasha", "PD"), ("sookshma", "SK"), ("prana", "PR"),
            ]:
                lord = dasha_active_now.get(level)
                end  = (dasha_active_now.get(f"{level}_end") or "")[:10]
                if lord:
                    chain_parts.append(f"{lord} {label}" + (f" (until {end})" if end else ""))
            if chain_parts:
                lines.append(f"Active Dasha Chain: {' → '.join(chain_parts)}")
        else:
            # Fallback: Mahadasha + Antardasha from AstrologicalState
            dasha_line = f"Current Dasha: {md.planet} Mahadasha (ends {md.end_date})"
            if ad:
                dasha_line += f" | Antardasha: {ad.planet}"
            lines.append(dasha_line)

    if hasattr(s, "major_transits") and s.major_transits:
        transits = ", ".join(f"{t.planet} in {t.current_sign}" for t in s.major_transits[:4])
        lines.append(f"Major Transits: {transits}")
    lines.append("[END ASTROLOGICAL STATE]")
    return "\n".join(lines)
