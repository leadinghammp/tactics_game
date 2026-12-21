"""
weapons.py - Melee weapon type system (the "pentagon")

NEW MODULE. items.py's WeaponType enum (comment: "Weapon types for
triangle") only ever had SWORD/LANCE/AXE/BOW/TOME/STAFF — no DAGGER, no
HAMMER, and no matchup logic existed anywhere. This module supplies the
five-type melee pentagon (Sword/Axe/Hammer/Dagger/Lance, 2 strong/2 weak
each) finalized in design. See ARCHITECTURE.md for the full audit.

items.py should import WeaponType from here going forward instead of
defining its own — see items_patch.py for the corrected enum.
"""

from enum import Enum
from typing import Literal


class WeaponType(Enum):
    """Corrected weapon type list. DAGGER and HAMMER were missing
    entirely from the original items.py enum. BOW, TOME, and STAFF are
    kept here too so this can fully replace the old enum — only SWORD,
    AXE, HAMMER, DAGGER, and LANCE participate in the pentagon below."""
    SWORD = "sword"
    LANCE = "lance"
    AXE = "axe"
    HAMMER = "hammer"      # NEW — previously had no weapon items or type
    DAGGER = "dagger"      # NEW — previously IRON_DAGGER was mistyped as SWORD
    BOW = "bow"
    TOME = "tome"
    STAFF = "staff"


MELEE_TYPES = {WeaponType.SWORD, WeaponType.AXE, WeaponType.HAMMER,
               WeaponType.DAGGER, WeaponType.LANCE}

# Pentagon: each melee weapon beats the next two clockwise, loses to the
# previous two. Sword -> Axe -> Hammer -> Dagger -> Lance -> (Sword)
WEAPON_CHART: dict[WeaponType, dict[str, list[WeaponType]]] = {
    WeaponType.SWORD: {"strong": [WeaponType.AXE, WeaponType.HAMMER], "weak": [WeaponType.DAGGER, WeaponType.LANCE]},
    WeaponType.AXE: {"strong": [WeaponType.HAMMER, WeaponType.DAGGER], "weak": [WeaponType.SWORD, WeaponType.LANCE]},
    WeaponType.HAMMER: {"strong": [WeaponType.DAGGER, WeaponType.LANCE], "weak": [WeaponType.SWORD, WeaponType.AXE]},
    WeaponType.DAGGER: {"strong": [WeaponType.LANCE, WeaponType.SWORD], "weak": [WeaponType.AXE, WeaponType.HAMMER]},
    WeaponType.LANCE: {"strong": [WeaponType.SWORD, WeaponType.AXE], "weak": [WeaponType.HAMMER, WeaponType.DAGGER]},
}

MatchupResult = Literal["strong", "weak", "neutral"]

WEAPON_MATCHUP_MODIFIERS = {
    "strong": {"accuracy_bonus": 15, "dmg_tier_bonus": 1},
    "neutral": {"accuracy_bonus": 0, "dmg_tier_bonus": 0},
    "weak": {"accuracy_bonus": -15, "dmg_tier_bonus": -1},
}


def get_weapon_matchup(attacker: WeaponType, defender: WeaponType) -> MatchupResult:
    """Only meaningful for the 5 melee types. Bow/Tome/Staff always
    return 'neutral' here — they're not part of the melee pentagon and
    are governed by range/element rules instead (see elements.py)."""
    if attacker not in MELEE_TYPES or defender not in MELEE_TYPES:
        return "neutral"
    if attacker == defender:
        return "neutral"
    chart = WEAPON_CHART[attacker]
    if defender in chart["strong"]:
        return "strong"
    if defender in chart["weak"]:
        return "weak"
    return "neutral"


def validate_pentagon() -> bool:
    for w in WeaponType:
        if w not in MELEE_TYPES:
            continue
        strong = WEAPON_CHART[w]["strong"]
        weak = WEAPON_CHART[w]["weak"]
        if len(strong) != 2 or len(weak) != 2:
            return False
        for s in strong:
            if get_weapon_matchup(s, w) != "weak":
                return False
    return True


assert validate_pentagon(), "WEAPON_CHART is inconsistent — this should never fail"
