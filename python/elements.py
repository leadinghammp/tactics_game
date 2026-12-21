"""
elements.py - Elemental magic type system

NEW MODULE. Nothing like this existed before this audit: skills.py had
Fire/Wind/Lightning/Holy Light as flavor names with no shared type system,
and no matchup logic anywhere in the codebase. This module is the single
source of truth for the six-element team-cycle chart finalized in design:

    Team Grounded (Water, Earth)  beats  Team Radiant (Fire, Light)
    Team Radiant  (Fire, Light)   beats  Team Elusive (Wind, Dark)
    Team Elusive  (Wind, Dark)    beats  Team Grounded (Water, Earth)

Within a team, the two elements are neutral to each other.
"""

from enum import Enum
from typing import Literal


class Element(Enum):
    """The six magic elements. Replaces the old bare strings
    ("fire", "wind", "lightning") scattered through skills.py."""
    FIRE = "fire"
    WATER = "water"
    WIND = "wind"
    EARTH = "earth"
    DARK = "dark"
    LIGHT = "light"


class ElementTeam(Enum):
    GROUNDED = "grounded"   # Water, Earth
    RADIANT = "radiant"     # Fire, Light
    ELUSIVE = "elusive"     # Wind, Dark


TEAM_OF = {
    Element.WATER: ElementTeam.GROUNDED,
    Element.EARTH: ElementTeam.GROUNDED,
    Element.FIRE: ElementTeam.RADIANT,
    Element.LIGHT: ElementTeam.RADIANT,
    Element.WIND: ElementTeam.ELUSIVE,
    Element.DARK: ElementTeam.ELUSIVE,
}

# Team beats team, cyclically.
TEAM_BEATS = {
    ElementTeam.GROUNDED: ElementTeam.RADIANT,
    ElementTeam.RADIANT: ElementTeam.ELUSIVE,
    ElementTeam.ELUSIVE: ElementTeam.GROUNDED,
}

# Explicit pairwise chart, kept alongside the team logic so nothing has to
# be recomputed at runtime and so the exact 12 matchups are visible and
# auditable in one place. Derived from (and must stay consistent with)
# TEAM_OF + TEAM_BEATS above.
ELEMENT_CHART: dict[Element, dict[str, list[Element]]] = {
    Element.FIRE: {"strong": [Element.DARK, Element.WIND], "weak": [Element.WATER, Element.EARTH]},
    Element.WATER: {"strong": [Element.FIRE, Element.LIGHT], "weak": [Element.WIND, Element.DARK]},
    Element.WIND: {"strong": [Element.WATER, Element.EARTH], "weak": [Element.FIRE, Element.LIGHT]},
    Element.EARTH: {"strong": [Element.FIRE, Element.LIGHT], "weak": [Element.WIND, Element.DARK]},
    Element.DARK: {"strong": [Element.WATER, Element.EARTH], "weak": [Element.FIRE, Element.LIGHT]},
    Element.LIGHT: {"strong": [Element.WIND, Element.DARK], "weak": [Element.WATER, Element.EARTH]},
}

MatchupResult = Literal["strong", "weak", "neutral"]

# Mechanical effect of a matchup. Mirrors the accuracy/multiplier fields
# already used by Skill and Weapon in the rest of the codebase, so this
# plugs into existing damage-calculation code without inventing new units.
ELEMENT_MATCHUP_MODIFIERS = {
    "strong": {"dmg_multiplier_bonus": 0.20, "accuracy_bonus": 10},
    "neutral": {"dmg_multiplier_bonus": 0.0, "accuracy_bonus": 0},
    "weak": {"dmg_multiplier_bonus": -0.20, "accuracy_bonus": -10},
}


def get_element_matchup(attacker: Element, defender: Element) -> MatchupResult:
    """Returns 'strong', 'weak', or 'neutral' from attacker's perspective."""
    if attacker == defender:
        return "neutral"
    if defender in ELEMENT_CHART[attacker]["strong"]:
        return "strong"
    if defender in ELEMENT_CHART[attacker]["weak"]:
        return "weak"
    return "neutral"


def get_team(element: Element) -> ElementTeam:
    return TEAM_OF[element]


def validate_chart() -> bool:
    """Sanity check: every element must have exactly 2 strong, 2 weak,
    1 neutral matchup, and the chart must be internally symmetric
    (A strong vs B implies B weak vs A). Run this in tests/CI."""
    all_elements = list(Element)
    for e in all_elements:
        strong = ELEMENT_CHART[e]["strong"]
        weak = ELEMENT_CHART[e]["weak"]
        if len(strong) != 2 or len(weak) != 2:
            return False
        others = [o for o in all_elements if o != e]
        neutral = [o for o in others if o not in strong and o not in weak]
        if len(neutral) != 1:
            return False
        for s in strong:
            if get_element_matchup(s, e) != "weak":
                return False
        for w in weak:
            if get_element_matchup(w, e) != "strong":
                return False
    return True


assert validate_chart(), "ELEMENT_CHART is inconsistent — this should never fail"
