import re
import logging
from typing import Optional
from app.schemas.session_state import SessionState, OnboardingStage

logger = logging.getLogger("kundali.onboarding")

class OnboardingManager:
    """
    Deterministic manager for conversational onboarding.
    Extracts entities, updates session state, and manages stages.
    """
    
    # Regex patterns for deterministic extraction
    DATE_PATTERN = r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})"
    # Only allow colon as separator to avoid matching date fragments like "24.08" in "24.08.1995"
    TIME_PATTERN = r"\b(\d{1,2}):(\d{2})\b"

    def __init__(self, state: SessionState):
        self.state = state

    def process_message(self, message: str) -> bool:
        """
        Extracts entities from message and updates state.
        Returns True if state was changed.
        """
        changed = False
        
        # 1. Extract DOB
        dob_match = re.search(self.DATE_PATTERN, message)
        if dob_match and not self.state.dob:
            d, m, y = dob_match.groups()
            self.state.dob = f"{d.zfill(2)}-{m.zfill(2)}-{y}"
            logger.info("[Onboarding] Extracted DOB: %s", self.state.dob)
            changed = True

        # 2. Extract TOB
        tob_match = re.search(self.TIME_PATTERN, message)
        if tob_match and not self.state.tob:
            h, min_val = tob_match.groups()
            self.state.tob = f"{h.zfill(2)}:{min_val}"
            logger.info("[Onboarding] Extracted TOB: %s", self.state.tob)
            changed = True

        # 3. Name detection — extract regardless of stage so single-message submissions work
        if not self.state.user_name:
            msg_lower = message.lower()
            name = None
            for phrase in ("my name is", "mera naam hai", "mera naam", "i am", "mai hun", "mai hoon", "naam hai"):
                if phrase in msg_lower:
                    idx = msg_lower.index(phrase) + len(phrase)
                    candidate = message[idx:].split(",")[0].strip().strip(".,!?").strip()
                    if len(candidate) > 1:
                        name = candidate
                        break
            # Fallback: if stage is ASK_NAME, treat the first word as name
            if not name and self.state.current_stage == OnboardingStage.ASK_NAME:
                first_token = message.split()[0].strip(".,!?") if message.split() else ""
                if len(first_token) > 1:
                    name = first_token
            if name:
                self.state.user_name = name
                logger.info("[Onboarding] Extracted Name: %s", name)
                changed = True

        # 4. Place detection — extract regardless of stage so single-message submissions work
        if not self.state.birth_place:
            msg_lower = message.lower()
            place = None
            for phrase in ("i was born in", "born in", "birth place is", "birthplace is",
                           "place is", "place", "sthan", "jagah", "from"):
                if phrase in msg_lower:
                    idx = msg_lower.index(phrase) + len(phrase)
                    candidate = message[idx:].split(",")[0].strip().strip(".,!?").strip()
                    if len(candidate) > 2:
                        place = candidate
                        break
            # Fallback: if stage is ASK_BIRTH_PLACE, use the whole cleaned message as place
            if not place and self.state.current_stage == OnboardingStage.ASK_BIRTH_PLACE:
                candidate = message.strip().strip(".,!?").strip()
                if len(candidate) > 2:
                    place = candidate
            if place:
                self.state.birth_place = place
                logger.info("[Onboarding] Extracted Birth Place: %s", place)
                changed = True

        if changed:
            self.update_stage()
            
        return changed

    def update_stage(self):
        """Deterministic stage transition logic."""
        if not self.state.user_name:
            self.state.current_stage = OnboardingStage.ASK_NAME
        elif not self.state.dob:
            self.state.current_stage = OnboardingStage.ASK_DOB
        elif not self.state.tob:
            self.state.current_stage = OnboardingStage.ASK_TOB
        elif not self.state.birth_place:
            self.state.current_stage = OnboardingStage.ASK_BIRTH_PLACE
        else:
            if not self.state.onboarding_completed:
                self.state.current_stage = OnboardingStage.READY_FOR_CHART
                self.state.onboarding_completed = True
            elif self.state.chart_generated:
                self.state.current_stage = OnboardingStage.CONSULTATION

    async def geocode_and_save(self) -> bool:
        """
        Geocode state.birth_place → (lat, lon) and store on SessionState.
        Safe to call multiple times — short-circuits if already geocoded.
        Returns True if lat/lon are now available.
        """
        if not self.state.birth_place:
            return False
        if self.state.lat is not None and self.state.lon is not None:
            return True
        from app.utils.geocode import geocode_place
        result = await geocode_place(self.state.birth_place)
        if result:
            self.state.lat, self.state.lon = result
            logger.info(
                "[Onboarding] Geocoded '%s' → lat=%.4f, lon=%.4f",
                self.state.birth_place, self.state.lat, self.state.lon,
            )
            return True
        logger.warning("[Onboarding] Could not geocode '%s' — chart will use default coords", self.state.birth_place)
        return False

    def get_next_question(self) -> str:
        """Returns the deterministic question for the current stage."""
        questions = {
            OnboardingStage.ASK_NAME: "Namaste! I am your Vedic guide. May I know your full name to begin our journey?",
            OnboardingStage.ASK_DOB: f"Namaste {self.state.user_name or ''}! Please provide your Date of Birth (DD-MM-YYYY).",
            OnboardingStage.ASK_TOB: "Thank you. Now, what was your exact Time of Birth (HH:MM)?",
            OnboardingStage.ASK_BIRTH_PLACE: "And finally, where were you born (City, Country)?",
            OnboardingStage.READY_FOR_CHART: "I have all the details needed to calculate your cosmic blueprint. One moment please...",
        }
        return questions.get(self.state.current_stage, "")
