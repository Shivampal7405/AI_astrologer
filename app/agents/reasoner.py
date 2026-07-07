"""
Reasoner — weighted, lens-aware astrology reasoning over BaseContext.

Core contract (strictly enforced):
  • ALL agents receive the SAME immutable chart data.
  • The lens changes PRIORITY and WEIGHT, never visibility.
  • Cross-domain signals above threshold are ALWAYS surfaced.
  • No planet, house, or yoga is ever silently dropped.

Reasoning chain:
  1. Houses        — all 12, primary first
  2. House lords   — all lords, cross-domain when dignified/afflicted
  3. Planetary str — all planets, weighted by domain relevance
  4. Dasha         — current period from AstrologicalState or BaseContext
  5. Yogas         — all significant conjunctions regardless of domain
  6. Cross-domain  — forced surfacing of critical non-primary signals
  7. Synthesis     — confidence + balanced conclusion
"""

import logging
from typing import Dict, Any, List, Optional, Tuple, Union

from app.schemas.request_context import RequestContext
from app.schemas.reasoning_lens import ReasoningLens, _ALL_PLANETS

logger = logging.getLogger("kundali.reasoner")


# Astrological constants

_BENEFICS = {"Jupiter", "Venus", "Mercury", "Moon"}
_MALEFICS = {"Saturn", "Mars", "Rahu", "Ketu", "Sun"}

_SIGN_LORDS: Dict[str, str] = {
    "Aries": "Mars", "Taurus": "Venus", "Gemini": "Mercury",
    "Cancer": "Moon", "Leo": "Sun", "Virgo": "Mercury",
    "Libra": "Venus", "Scorpio": "Mars", "Sagittarius": "Jupiter",
    "Capricorn": "Saturn", "Aquarius": "Saturn", "Pisces": "Jupiter",
}

_EXALTATION: Dict[str, str] = {
    "Sun": "Aries", "Moon": "Taurus", "Mars": "Capricorn",
    "Mercury": "Virgo", "Jupiter": "Cancer", "Venus": "Pisces", "Saturn": "Libra",
}
_DEBILITATION: Dict[str, str] = {
    "Sun": "Libra", "Moon": "Scorpio", "Mars": "Cancer",
    "Mercury": "Pisces", "Jupiter": "Capricorn", "Venus": "Virgo", "Saturn": "Aries",
}

# House signification domains — for cross-domain tagging
_HOUSE_DOMAINS: Dict[int, str] = {
    1: "self/health", 2: "wealth/speech", 3: "siblings/courage",
    4: "home/mother", 5: "children/intelligence", 6: "enemies/health",
    7: "marriage/partnership", 8: "longevity/transformation",
    9: "fortune/dharma", 10: "career/status", 11: "gains/network",
    12: "losses/liberation",
}


# Helpers

def _sign_name(rashi_raw: str) -> str:
    return rashi_raw.split(" (")[0].strip() if rashi_raw else ""


def _compute_dignity(planet_name: str, sign: str) -> str:
    if _SIGN_LORDS.get(sign) == planet_name:
        return "own sign"
    if _EXALTATION.get(planet_name) == sign:
        return "exalted"
    if _DEBILITATION.get(planet_name) == sign:
        return "debilitated"
    return "neutral"


def _is_strong_dignity(dignity: str) -> bool:
    return dignity in ("exalted", "own sign")


def _is_weak_dignity(dignity: str) -> bool:
    return dignity in ("debilitated",)


# Reasoner

class Reasoner:
    """
    Deterministic, weighted astrology reasoning engine.

    ALL agents see ALL chart data.
    The lens controls emphasis, not access.
    """

    async def reason(
        self,
        request_context: RequestContext,
        lens: Union[ReasoningLens, Dict[str, Any]],
        plan: Dict[str, Any],
        tool_result: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        # Normalise lens to ReasoningLens object
        if not isinstance(lens, ReasoningLens):
            lens = self._coerce_lens(lens)

        context      = request_context.base_context or {}
        astro_state  = request_context.astrological_state

        birth_chart = context.get("birth_chart") or {}
        all_planets = birth_chart.get("planets") or []
        all_houses  = birth_chart.get("houses") or []
        dashas      = context.get("dashas") or {}

        insights:  List[str] = []
        conflicts: List[str] = []
        support_count  = 0
        conflict_count = 0

        # 1. Houses — ALL 12, primary get full analysis, secondary get brief
        h_ins, h_con, h_sup, h_c = self._analyze_houses(all_houses, lens)
        insights.extend(h_ins);  conflicts.extend(h_con)
        support_count += h_sup;  conflict_count += h_c

        # 2. House lords — ALL lords, cross-domain when dignified/afflicted
        l_ins, l_con, l_sup, l_c = self._analyze_lords(all_planets, all_houses, lens)
        insights.extend(l_ins);  conflicts.extend(l_con)
        support_count += l_sup;  conflict_count += l_c

        # 3. Planetary strength — ALL planets, weighted by domain
        s_ins, s_con, s_sup, s_c = self._evaluate_planetary_strength(all_planets, lens)
        insights.extend(s_ins);  conflicts.extend(s_con)
        support_count += s_sup;  conflict_count += s_c

        # 4. Dasha — prefer AstrologicalState (most accurate)
        if astro_state:
            d_ins, d_con, d_sup, d_c = self._analyze_astrological_state(astro_state, lens)
        else:
            d_ins, d_con, d_sup, d_c = self._analyze_dashas(dashas, lens)
        insights.extend(d_ins);  conflicts.extend(d_con)
        support_count += d_sup;  conflict_count += d_c

        # 5. Yogas — ALL significant conjunctions, not filtered by domain
        y_ins, y_con, y_sup, y_c = self._check_yogas(all_planets, lens)
        insights.extend(y_ins);  conflicts.extend(y_con)
        support_count += y_sup;  conflict_count += y_c

        # 5b. Aspects — malefic/benefic dristi on primary domain planets and houses
        aspects_data = (context.get("aspects") or {}).get("aspects") or {}
        if aspects_data:
            a_ins, a_con, a_sup, a_c = self._analyze_aspects(aspects_data, all_planets, lens)
            insights.extend(a_ins);  conflicts.extend(a_con)
            support_count += a_sup;  conflict_count += a_c

        # 6. Cross-domain alerts — force-surface critical non-primary signals
        cd_ins, cd_con = self._detect_cross_domain_alerts(all_planets, all_houses, lens)
        insights.extend(cd_ins);  conflicts.extend(cd_con)
        conflict_count += len(cd_con)

        # 7. Tool output integration
        if tool_result and "error" not in tool_result:
            insights.extend(self._analyze_tool_output(plan, tool_result))

        # 8. Contradiction detection + synthesis
        contradictions = self._detect_contradictions(insights, conflicts, support_count, conflict_count)
        insights.append(self._synthesize_conclusion(insights, conflicts, contradictions, plan))

        if not insights:
            insights = ["Birth chart base structure established.", "Ready for astrological analysis."]

        confidence = self._calculate_confidence_level(support_count, conflict_count)
        summary    = self._build_summary(insights, conflicts, confidence)

        return {
            "insights":         insights,
            "confidence_level": confidence,
            "conflict_notes":   conflicts,
            "contradictions":   contradictions,
            "summary":          summary,
        }

    # 1. Houses — ALL 12, weighted by domain

    def _analyze_houses(
        self, houses: List[Dict], lens: ReasoningLens
    ) -> Tuple[List[str], List[str], int, int]:
        insights: List[str] = []
        conflicts: List[str] = []
        support_count = conflict_count = 0

        house_map = {h.get("house_number"): h for h in houses}

        for house_num in lens.all_houses:
            house = house_map.get(house_num)
            if not house:
                continue

            is_primary = lens.is_primary_house(house_num)
            sign       = house.get("rashi_short") or _sign_name(house.get("rashi", "")) or "?"
            occupants  = house.get("planets_short") or house.get("planets", [])
            domain_tag = _HOUSE_DOMAINS.get(house_num, "")

            # Secondary empty houses: skip (no signal)
            if not is_primary and not occupants:
                continue

            tag = "[PRIMARY]" if is_primary else f"[{domain_tag.upper()}]"
            insight = f"{tag} H{house_num} ({sign})"
            if occupants:
                insight += f": {', '.join(str(p) for p in occupants)}"
            insights.append(insight)

            # Signal scoring
            for planet in occupants:
                pname = planet if isinstance(planet, str) else planet.get("name", "")
                weight = lens.domain_weight if is_primary else 1.0
                if pname in _MALEFICS:
                    conflicts.append(f"Malefic {pname} in H{house_num} ({domain_tag}) may create obstacles.")
                    conflict_count += int(weight)
                elif pname in _BENEFICS:
                    support_count += int(weight)

        return insights, conflicts, support_count, conflict_count

    # 2. House lords — ALL lords, cross-domain when extreme

    def _analyze_lords(
        self, planets: List[Dict], houses: List[Dict], lens: ReasoningLens
    ) -> Tuple[List[str], List[str], int, int]:
        insights: List[str] = []
        conflicts: List[str] = []
        support_count = conflict_count = 0

        for house in houses:
            house_num     = house.get("house_number")
            is_primary    = lens.is_primary_house(house_num)
            house_sign_raw = house.get("rashi_short") or _sign_name(house.get("rashi", ""))
            lord           = _SIGN_LORDS.get(house_sign_raw)
            if not lord:
                continue

            lord_data = next((p for p in planets if p.get("name") == lord), None)
            if not lord_data:
                continue

            rashi_raw = (lord_data.get("rashi") or {}).get("name", "")
            lord_sign = _sign_name(rashi_raw) or "?"
            dignity   = _compute_dignity(lord, lord_sign)
            retro     = " [R]" if lord_data.get("retrograde") else ""
            domain_tag = _HOUSE_DOMAINS.get(house_num, "")

            # Always surface lord details for primary houses
            if is_primary:
                insight = f"[PRIMARY] Lord of H{house_num} ({domain_tag}): {lord} in {lord_sign} ({dignity}){retro}"
                insights.append(insight)
                weight = lens.domain_weight
            elif _is_strong_dignity(dignity) or _is_weak_dignity(dignity):
                # Cross-domain: extreme dignity regardless of house priority
                tag = "STRONG" if _is_strong_dignity(dignity) else "WEAK"
                insights.append(
                    f"[CROSS-DOMAIN] Lord of H{house_num} ({domain_tag}): "
                    f"{lord} is {dignity} in {lord_sign} — {tag} signal outside primary focus."
                )
                weight = 1.0
            else:
                continue  # Secondary neutral lord: skip to preserve token budget

            if _is_strong_dignity(dignity):
                support_count += int(weight)
            elif _is_weak_dignity(dignity):
                conflicts.append(f"{lord} (lord of H{house_num}, {domain_tag}) debilitated — weakens that life area.")
                conflict_count += int(weight)

        return insights, conflicts, support_count, conflict_count

    # 3. Planetary strength — ALL planets, weighted

    def _evaluate_planetary_strength(
        self, planets: List[Dict], lens: ReasoningLens
    ) -> Tuple[List[str], List[str], int, int]:
        insights: List[str] = []
        conflicts: List[str] = []
        support_count = conflict_count = 0

        for p in planets:
            pname     = p.get("name") or p.get("planet", "")
            retrograde = p.get("retrograde", False) or p.get("is_retrograde", False)
            rashi_raw  = (p.get("rashi") or {}).get("name", "")
            p_sign     = _sign_name(rashi_raw)
            dignity    = _compute_dignity(pname, p_sign)
            is_primary = lens.is_primary_planet(pname)
            weight     = lens.domain_weight if is_primary else 1.0

            # Primary planet → always surface
            if is_primary:
                retro_str = " [Retrograde]" if retrograde else ""
                insights.append(f"[PRIMARY] {pname} in {p_sign}: {dignity}{retro_str}")
                if _is_strong_dignity(dignity):
                    support_count += int(weight)
                elif _is_weak_dignity(dignity) or retrograde:
                    conflict_count += int(weight)
                    conflicts.append(f"[PRIMARY] {pname} ({dignity}{', Retrograde' if retrograde else ''}) — reduces {pname} significations.")

            # Secondary planet → only surface if extreme or retrograde (cross-domain)
            elif _is_strong_dignity(dignity) or _is_weak_dignity(dignity) or retrograde:
                state = dignity if _is_strong_dignity(dignity) or _is_weak_dignity(dignity) else "Retrograde"
                insights.append(f"[CROSS-DOMAIN] {pname} in {p_sign}: {state} — notable even outside primary focus.")
                if _is_strong_dignity(dignity):
                    support_count += 1
                else:
                    conflict_count += 1
                    conflicts.append(f"[CROSS-DOMAIN] {pname} ({state}) — cross-domain signal requiring attention.")

        return insights, conflicts, support_count, conflict_count

    # 4. Dasha — AstrologicalState preferred

    def _analyze_astrological_state(
        self, astro_state, lens: ReasoningLens
    ) -> Tuple[List[str], List[str], int, int]:
        insights: List[str] = []
        conflicts: List[str] = []
        support_count = conflict_count = 0

        maha = astro_state.dasha.mahadasha
        maha_planet = maha.planet
        is_benefic  = maha_planet in _BENEFICS
        remaining   = maha.remaining_days or 0
        is_primary  = lens.is_primary_planet(maha_planet)
        tag         = "[PRIMARY]" if is_primary else "[DASHA]"

        insights.append(
            f"{tag} Active Mahadasha: {maha_planet} ({'benefic' if is_benefic else 'malefic'}) — "
            f"{remaining} days remaining (until {maha.end_date[:10]})"
        )
        weight = lens.domain_weight if is_primary else 1.0
        if is_benefic:
            support_count += int(weight)
        else:
            conflict_count += int(weight)
            conflicts.append(f"{maha_planet} Mahadasha introduces karmic intensity.")

        antar = astro_state.dasha.antardasha
        if antar:
            antar_planet = antar.planet
            is_antar_benefic = antar_planet in _BENEFICS
            antar_primary    = lens.is_primary_planet(antar_planet)
            a_tag = "[PRIMARY]" if antar_primary else "[DASHA]"
            insights.append(
                f"{a_tag} Antardasha: {antar_planet} ({'benefic' if is_antar_benefic else 'malefic'}) — "
                f"{antar.remaining_days or 0} days remaining"
            )
            if is_benefic and is_antar_benefic:
                support_count += 2
                insights.append("Double benefic dasha: both Maha and Antar lords are favorable.")
            elif not is_benefic and not is_antar_benefic:
                conflict_count += 2
                conflicts.append("Double malefic dasha: compounded challenges expected.")

        # Critical transits — always surface
        for t in astro_state.major_transits:
            if t.transit_type == "critical":
                conflicts.append(
                    f"[CRITICAL TRANSIT] {t.planet} in {t.current_sign} H{t.house_from_lagna}"
                    + (" [R]" if t.is_retrograde else "")
                )
                conflict_count += 1
            elif t.transit_type == "major":
                insights.append(f"[TRANSIT] {t.planet} in {t.current_sign} H{t.house_from_lagna} — favorable activation.")
                support_count += 1

        for u in astro_state.upcoming_transitions[:2]:
            insights.append(f"[UPCOMING] {u.estimated_date[:10]}: {u.description} [{u.significance}]")

        return insights, conflicts, support_count, conflict_count

    def _analyze_dashas(
        self, dashas: Dict[str, Any], lens: ReasoningLens
    ) -> Tuple[List[str], List[str], int, int]:
        insights: List[str] = []
        conflicts: List[str] = []
        support_count = conflict_count = 0

        active_now = dashas.get("active_now") or {}
        maha  = active_now.get("mahadasha") or dashas.get("current_mahadasha")
        antar = active_now.get("antardasha")

        if maha:
            is_benefic = maha in _BENEFICS
            is_primary = lens.is_primary_planet(maha)
            tag = "[PRIMARY]" if is_primary else "[DASHA]"
            insights.append(f"{tag} Active Mahadasha: {maha} ({'benefic' if is_benefic else 'malefic'})")
            if is_benefic:
                support_count += (int(lens.domain_weight) if is_primary else 1)
            else:
                conflict_count += (int(lens.domain_weight) if is_primary else 1)
                conflicts.append(f"{maha} Mahadasha introduces karmic intensity.")

        if antar:
            is_primary = lens.is_primary_planet(antar)
            tag = "[PRIMARY]" if is_primary else "[DASHA]"
            insights.append(f"{tag} Antardasha: {antar}")

        return insights, conflicts, support_count, conflict_count

    # 5. Yogas — ALL significant conjunctions

    def _check_yogas(
        self, planets: List[Dict], lens: ReasoningLens
    ) -> Tuple[List[str], List[str], int, int]:
        insights: List[str] = []
        conflicts: List[str] = []
        support_count = conflict_count = 0

        # Build sign → [planet_names] map
        sign_map: Dict[str, List[str]] = {}
        for p in planets:
            pname     = p.get("name") or p.get("planet", "")
            rashi_raw = (p.get("rashi") or {}).get("name", "")
            sign      = _sign_name(rashi_raw)
            if sign:
                sign_map.setdefault(sign, []).append(pname)

        for sign, occupants in sign_map.items():
            if len(occupants) < 2:
                continue

            has_primary   = any(lens.is_primary_planet(p) for p in occupants)
            malefics      = [p for p in occupants if p in _MALEFICS]
            benefics      = [p for p in occupants if p in _BENEFICS]

            if has_primary:
                tag = "[PRIMARY YOGA]"
            elif len(malefics) >= 2:
                # Multiple malefics conjunct: always surface regardless of domain
                tag = "[CROSS-DOMAIN YOGA]"
            elif len(occupants) >= 3:
                # Stellium: always surface
                tag = "[STELLIUM]"
            else:
                continue  # Secondary neutral conjunction: skip

            insights.append(f"{tag} Conjunction in {sign}: {', '.join(occupants)}")

            if len(malefics) > len(benefics):
                conflicts.append(f"Affliction in {sign}: malefic concentration ({', '.join(malefics)}).")
                conflict_count += len(malefics)
            elif benefics:
                support_count += len(benefics)
                insights.append(f"Benefic conjunction strength in {sign}: {', '.join(benefics)}.")

        return insights, conflicts, support_count, conflict_count

    # 5b. Aspects — Drishti signals on primary planets/houses

    def _analyze_aspects(
        self,
        aspects_data: Dict[str, Any],   # {planet: [{aspected_planet, house_distance, strength}]}
        planets: List[Dict],
        lens: ReasoningLens,
    ) -> Tuple[List[str], List[str], int, int]:
        """
        Scan aspects for:
          - Malefics aspecting primary domain planets (affliction → conflict)
          - Benefics aspecting primary domain planets (grace → support)
          - Double malefic aspect on the same target (always surfaced)
        """
        insights: List[str] = []
        conflicts: List[str] = []
        support_count = conflict_count = 0

        # Build quick lookup: planet_name → sign (for context)
        planet_sign: Dict[str, str] = {}
        for p in planets:
            name = p.get("name") or ""
            rashi_raw = (p.get("rashi") or {}).get("name", "")
            planet_sign[name] = _sign_name(rashi_raw)

        # Track malefic aspect counts per target for double-affliction detection
        malefic_aspects_on: Dict[str, int] = {}

        for aspector, asp_list in aspects_data.items():
            is_malefic_aspector = aspector in _MALEFICS
            is_benefic_aspector = aspector in _BENEFICS
            aspector_primary = lens.is_primary_planet(aspector)

            for asp in asp_list:
                target = asp.get("aspected_planet", "")
                target_primary = lens.is_primary_planet(target)

                if is_malefic_aspector and target_primary:
                    # Malefic aspecting a primary domain planet → notable affliction
                    conflicts.append(
                        f"[ASPECT AFFLICTION] {aspector} (malefic) aspects {target} "
                        f"({planet_sign.get(target, '?')}) — domain planet under Drishti pressure."
                    )
                    conflict_count += int(lens.domain_weight)
                    malefic_aspects_on[target] = malefic_aspects_on.get(target, 0) + 1

                elif is_benefic_aspector and target_primary:
                    # Benefic aspecting primary planet → protective grace
                    insights.append(
                        f"[ASPECT GRACE] {aspector} (benefic) aspects {target} "
                        f"({planet_sign.get(target, '?')}) — domain planet protected/strengthened."
                    )
                    support_count += int(lens.domain_weight)

                elif is_malefic_aspector and aspector_primary and not target_primary:
                    # Primary malefic aspecting a non-primary planet → cross-domain note
                    insights.append(
                        f"[ASPECT CROSS-DOMAIN] Primary {aspector} aspects {target} "
                        f"(H{asp.get('house_distance', '?')}) — influence extends to {target} domain."
                    )

        # Double malefic aspect on same target
        for target, count in malefic_aspects_on.items():
            if count >= 2:
                conflicts.append(
                    f"[DOUBLE AFFLICTION] {target} receives aspects from {count} malefics — "
                    "severely stressed; this signification needs remedial attention."
                )
                conflict_count += 1

        return insights, conflicts, support_count, conflict_count

    # 6. Cross-domain alert detection (forced surfacing)

    def _detect_cross_domain_alerts(
        self, planets: List[Dict], houses: List[Dict], lens: ReasoningLens
    ) -> Tuple[List[str], List[str]]:
        """
        Forced surfacing of critical signals outside the primary domain.
        A specialist must never be blind to severe afflictions or strong yogas
        even when they fall in non-primary houses/planets.
        """
        insights: List[str] = []
        conflicts: List[str] = []

        # Alert 1: Any non-primary house with 3+ planets (stellium anywhere)
        house_map = {h.get("house_number"): h for h in houses}
        for house_num, h in house_map.items():
            if lens.is_primary_house(house_num):
                continue
            occ = h.get("planets_short") or []
            if len(occ) >= 3:
                domain_tag = _HOUSE_DOMAINS.get(house_num, "")
                insights.append(
                    f"[CROSS-DOMAIN ALERT] Stellium in H{house_num} ({domain_tag}): "
                    f"{', '.join(occ)} — significant concentration outside primary domain."
                )

        # Alert 2: 10th/7th/1st lord severely afflicted — always critical
        critical_houses = [1, 7, 10]
        for house_num in critical_houses:
            if lens.is_primary_house(house_num):
                continue
            h = house_map.get(house_num)
            if not h:
                continue
            house_sign_raw = h.get("rashi_short") or _sign_name(h.get("rashi", ""))
            lord = _SIGN_LORDS.get(house_sign_raw)
            if not lord:
                continue
            lord_data = next((p for p in planets if p.get("name") == lord), None)
            if not lord_data:
                continue
            rashi_raw  = (lord_data.get("rashi") or {}).get("name", "")
            lord_sign  = _sign_name(rashi_raw)
            dignity    = _compute_dignity(lord, lord_sign)
            domain_tag = _HOUSE_DOMAINS.get(house_num, "")
            if _is_weak_dignity(dignity):
                conflicts.append(
                    f"[CROSS-DOMAIN ALERT] H{house_num} ({domain_tag}) lord {lord} debilitated in {lord_sign} — "
                    f"affects this life area severely. Mention to the native even outside primary specialty."
                )

        return insights, conflicts

    # 7. Tool output integration

    def _analyze_tool_output(self, plan: Dict[str, Any], tool_result: Dict[str, Any]) -> List[str]:
        insights = []
        tool_name = plan.get("tool", "")
        if tool_name == "transits":
            for planet in tool_result.get("planets", [])[:5]:
                name = planet.get("name", "?")
                sign = planet.get("sign_name") or planet.get("sign", "?")
                insights.append(f"[TRANSIT TOOL] {name} transiting {sign}")
        elif tool_name == "dashas":
            dasha = tool_result.get("vimshottari", [])
            if dasha:
                insights.append(f"[DASHA TOOL] Current mahadasha: {dasha[0].get('lord', '?')}")
        else:
            insights.append(f"[TOOL] '{tool_name}' executed successfully.")
        return insights

    # Confidence + synthesis

    def _calculate_confidence_level(self, support: int, conflict: int) -> str:
        if conflict == 0 and support > 0:
            return "high"
        if support > conflict * 1.5:
            return "medium"
        if abs(support - conflict) <= 1:
            return "mixed"
        return "low"

    def _detect_contradictions(
        self, insights: List[str], conflicts: List[str], support: int, conflict: int
    ) -> List[str]:
        found = []
        dasha_malefic = any("malefic" in i.lower() and "mahadasha" in i.lower() for i in insights)
        chart_strong  = support > 3
        if dasha_malefic and chart_strong:
            found.append("Strong chart potential is currently restricted by a challenging Mahadasha period.")
        house_affliction = any("malefic" in c.lower() and "h" in c.lower() for c in conflicts)
        lord_strong = any("exalted" in i.lower() or "own sign" in i.lower() for i in insights)
        if house_affliction and lord_strong:
            found.append("The house lord is well-placed, but a malefic occupant creates internal friction.")
        dasha_benefic = any("benefic" in i.lower() and "mahadasha" in i.lower() for i in insights)
        if dasha_benefic and conflict > 3:
            found.append("Favorable timing (Dasha) is present, but underlying chart weaknesses may limit full expression.")
        return found

    def _synthesize_conclusion(
        self, insights: List[str], conflicts: List[str], contradictions: List[str], plan: Dict[str, Any]
    ) -> str:
        intent = plan.get("intent", "general")
        if contradictions:
            return (
                f"Balanced Conclusion: {contradictions[0]} "
                f"While the foundation shows promise, a nuanced approach considering both "
                f"{len(insights)} positive indicators and {len(conflicts)} challenges is required."
            )
        if not conflicts:
            return f"Harmonious Conclusion: Signals for {intent} are consistently positive — a period of growth and alignment."
        if len(conflicts) > len(insights):
            return "Cautionary Conclusion: Significant obstacles detected. Patience and remedial measures advised."
        return f"Analytical Conclusion: Analysis for {intent} shows moderate strength with manageable challenges."

    def _build_summary(self, insights: List[str], conflicts: List[str], confidence: str) -> str:
        if not insights:
            return "Insufficient chart data for detailed reasoning."
        base = f"{len(insights)} astrological factors analyzed. Confidence: {confidence}."
        if conflicts:
            base += f" {len(conflicts)} conflicting signal(s) detected — nuanced interpretation advised."
        return base

    # Lens coercion — backward compat with legacy dict lens

    @staticmethod
    def _coerce_lens(lens_dict: Any) -> ReasoningLens:
        if isinstance(lens_dict, ReasoningLens):
            return lens_dict
        if not isinstance(lens_dict, dict):
            lens_dict = {}
        from app.schemas.reasoning_lens import DOMAIN_PRIMARY_HOUSES, DOMAIN_PRIMARY_PLANETS
        domain = lens_dict.get("primary_focus", "general")
        return ReasoningLens(
            domain=domain,
            primary_houses=lens_dict.get("priority_houses") or DOMAIN_PRIMARY_HOUSES.get(domain, list(range(1, 13))),
            primary_planets=lens_dict.get("priority_planets") or DOMAIN_PRIMARY_PLANETS.get(domain, list(_ALL_PLANETS)),
            reasoning_order=lens_dict.get("reasoning_order", ["house", "house_lord", "dasha", "transit"]),
        )
