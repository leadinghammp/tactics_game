"""
skills_patch.py - Corrections and additions to skills.py

Audit findings this file fixes:
  1. Skill had no `weapon_type` or `element` field at all — the melee
     pentagon and the elemental team-cycle had nowhere to attach to
     actual combat skills. Added both as optional fields.
  2. class_required only ever covered swordmaster/archer/mage/sage/
     cleric/paladin/rogue — "knight" (Garrett, Dimitri's base class)
     had zero skills defined anywhere, confirmed in the original
     story audit. Fixed with a starter Knight kit, plus a new
     Artificer kit for Percival/Hilde.
  3. "Lightning" is renamed to "Water" throughout (Element.WATER),
     matching the corrected elemental system. The FUSION_RECIPES key
     ("fire", "lightning") is renamed to ("fire", "water") to match.
  4. No Earth or Dark skill existed as actual code (Dark Mage Corvus
     and the Warlock class were flavor-only). Added EARTH and
     DARK_BOLT as real Skill entries.
  5. class_required strings are also updated to the new historical
     class names (see class_name_migration.py) — old strings are
     kept as class_required_legacy for save-compatibility.

None of this renames existing skill_ids that are already referenced
elsewhere (SWORD_SLASH, FIRE, etc.) — only WIND/LIGHTNING's identity
and the two new class kits are additive.
"""

from dataclasses import dataclass
from typing import Optional

from skills import Skill, SkillType  # unchanged base classes
from weapons import WeaponType
from elements import Element


@dataclass
class SkillPatched(Skill):
    """Adds weapon_type/element on top of the original Skill fields.
    Every original field is preserved untouched."""
    weapon_type: Optional[WeaponType] = None
    element: Optional[Element] = None
    class_required_legacy: Optional[str] = None  # old string, kept for old saves


# ═══════════════════════════════════════════════════════════════════════
# FIX: Water replaces Lightning (Element.WATER)
# ═══════════════════════════════════════════════════════════════════════

WATER = SkillPatched(
    skill_id="water",                      # was "lightning"
    name="Water",                          # was "Lightning"
    description="Elemental water bolt",
    skill_type=SkillType.MAGIC,
    class_required="thaumaturge",
    class_required_legacy="mage",
    level_required=1,
    unlock_type="default",
    dmg_stat="magic",
    dmg_multiplier=1.0,
    accuracy=90,
    cooldown=0,
    range_min=1,
    range_max=2,
    targets="single",
    area_radius=0,
    weapon_type=WeaponType.TOME,
    element=Element.WATER,
)

WIND = SkillPatched(
    skill_id="wind",
    name="Wind",
    description="Elemental wind gust",
    skill_type=SkillType.MAGIC,
    class_required="thaumaturge",
    class_required_legacy="mage",
    level_required=1,
    unlock_type="default",
    dmg_stat="magic",
    dmg_multiplier=1.0,
    accuracy=95,
    cooldown=0,
    range_min=1,
    range_max=2,
    targets="single",
    area_radius=0,
    weapon_type=WeaponType.TOME,
    element=Element.WIND,
)

FIRE = SkillPatched(
    skill_id="fire",
    name="Fire",
    description="Elemental fire bolt",
    skill_type=SkillType.MAGIC,
    class_required="thaumaturge",
    class_required_legacy="mage",
    level_required=1,
    unlock_type="default",
    dmg_stat="magic",
    dmg_multiplier=1.0,
    accuracy=90,
    cooldown=0,
    range_min=1,
    range_max=2,
    targets="single",
    area_radius=0,
    weapon_type=WeaponType.TOME,
    element=Element.FIRE,
)

# ═══════════════════════════════════════════════════════════════════════
# NEW: Earth (Geomancer — Bertram) and Dark (Warlock/Necromancer)
#      Neither existed as real code before this patch.
# ═══════════════════════════════════════════════════════════════════════

EARTH = SkillPatched(
    skill_id="earth",
    name="Earth",
    description="Elemental earth spike",
    skill_type=SkillType.MAGIC,
    class_required="thaumaturge",
    level_required=1,
    unlock_type="default",
    dmg_stat="magic",
    dmg_multiplier=1.1,
    accuracy=85,
    cooldown=0,
    range_min=1,
    range_max=2,
    targets="single",
    area_radius=0,
    weapon_type=WeaponType.TOME,
    element=Element.EARTH,
)

DARK_BOLT = SkillPatched(
    skill_id="dark_bolt",
    name="Dark Bolt",
    description="Bolt of corrupting shadow magic",
    skill_type=SkillType.MAGIC,
    class_required="thaumaturge",
    level_required=3,
    unlock_type="level",
    dmg_stat="magic",
    dmg_multiplier=1.1,
    accuracy=85,
    cooldown=0,
    range_min=1,
    range_max=2,
    targets="single",
    area_radius=0,
    status_effect="curse",
    status_duration=2,
    weapon_type=WeaponType.TOME,
    element=Element.DARK,
)

LIGHT_RAY = SkillPatched(
    skill_id="light_ray",
    name="Light Ray",
    description="Beam of sanctified light",
    skill_type=SkillType.MAGIC,
    class_required="chaplain",
    class_required_legacy="paladin",
    level_required=1,
    unlock_type="default",
    dmg_stat="magic",
    dmg_multiplier=1.0,
    accuracy=95,
    cooldown=0,
    range_min=1,
    range_max=2,
    targets="single",
    area_radius=0,
    weapon_type=WeaponType.TOME,
    element=Element.LIGHT,
)

# ═══════════════════════════════════════════════════════════════════════
# NEW: Knight base kit — class_required="knight" had ZERO skills in
#      the original file despite Garrett and Dimitri both being
#      Knights. Confirmed gap from the story/system audit.
# ═══════════════════════════════════════════════════════════════════════

AXE_CLEAVE = SkillPatched(
    skill_id="axe_cleave",
    name="Axe Cleave",
    description="Basic axe attack",
    skill_type=SkillType.PHYSICAL,
    class_required="man_at_arms",
    class_required_legacy="knight",
    level_required=1,
    unlock_type="default",
    dmg_stat="strength",
    dmg_multiplier=1.0,
    accuracy=85,
    cooldown=0,
    range_min=1,
    range_max=1,
    targets="single",
    area_radius=0,
    weapon_type=WeaponType.AXE,
)

SHIELD_WALL = SkillPatched(
    skill_id="shield_wall",
    name="Shield Wall",
    description="Self buff: +3 defense for 2 turns",
    skill_type=SkillType.SUPPORT,
    class_required="man_at_arms",
    class_required_legacy="knight",
    level_required=3,
    unlock_type="level",
    dmg_stat="strength",
    dmg_multiplier=0.0,
    accuracy=100,
    cooldown=3,
    range_min=0,
    range_max=0,
    targets="single",
    area_radius=0,
    weapon_type=WeaponType.AXE,
)

# ═══════════════════════════════════════════════════════════════════════
# NEW: Artificer base kit (Percival, Hilde) — Hammer had no skills
#      because Hammer didn't exist as a WeaponType until this audit.
# ═══════════════════════════════════════════════════════════════════════

HAMMER_STRIKE = SkillPatched(
    skill_id="hammer_strike",
    name="Hammer Strike",
    description="Basic warhammer attack",
    skill_type=SkillType.PHYSICAL,
    class_required="artificer",
    level_required=1,
    unlock_type="default",
    dmg_stat="strength",
    dmg_multiplier=1.15,
    accuracy=80,
    cooldown=0,
    range_min=1,
    range_max=1,
    targets="single",
    area_radius=0,
    weapon_type=WeaponType.HAMMER,
)

FORGE_MEND = SkillPatched(
    skill_id="forge_mend",
    name="Forge Mend",
    description="Field-repair a damaged weapon, restoring some uses",
    skill_type=SkillType.SUPPORT,
    class_required="artificer",
    level_required=5,
    unlock_type="level",
    dmg_stat="strength",
    dmg_multiplier=0.0,
    accuracy=100,
    cooldown=4,
    range_min=1,
    range_max=1,
    targets="single",
    area_radius=0,
    weapon_type=WeaponType.HAMMER,
)

NEW_AND_FIXED_SKILLS = {
    "water": WATER,
    "wind": WIND,
    "fire": FIRE,
    "earth": EARTH,
    "dark_bolt": DARK_BOLT,
    "light_ray": LIGHT_RAY,
    "axe_cleave": AXE_CLEAVE,
    "shield_wall": SHIELD_WALL,
    "hammer_strike": HAMMER_STRIKE,
    "forge_mend": FORGE_MEND,
}

# FUSION_RECIPES key rename: ("fire", "lightning") -> ("fire", "water")
FUSION_RECIPES_PATCH = {
    ("fire", "wind"): "wildfire",
    ("fire", "water"): "inferno",   # was ("fire", "lightning")
}
