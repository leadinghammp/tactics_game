"""
skills.py - Complete skill definitions and fusion system

Contains all skill definitions in the game with damage formulas, cooldowns,
unlock conditions, and fusion recipes for skill combinations.

CORRECTED VERSION — supersedes the original skills.py. Every fix from
the system audit is applied directly here rather than left as a
separate patch:
  - Added `weapon_type` and `element` fields to Skill so the melee
    pentagon (weapons.py) and elemental team-cycle (elements.py) have
    something to attach to. Every skill below is tagged.
  - class_required strings migrated to the new historical class names
    (cavalier/templar/yeoman/thaumaturge/chaplain/footpad/man_at_arms/
    savant/artificer). Old names kept on `class_required_legacy` for
    save-file compatibility.
  - "Lightning" renamed to "Water" (Element.WATER), including the
    FUSION_RECIPES key.
  - Added Earth, Dark Bolt, and Light Ray — Earth and Dark previously
    had zero real skill data despite Bertram/Corvus/Warlock all
    depending on them existing.
  - Added a full Man-at-Arms kit — "knight" had ZERO skills in the
    original file despite Garrett and Dimitri using that class since
    Chapter 1.
  - Added a full Artificer kit (Hammer) — new class, fills the Hammer
    weapon gap.
"""

from dataclasses import dataclass
from typing import Optional
from enum import Enum

from weapons import WeaponType
from elements import Element


class SkillType(Enum):
    """Skill categories"""
    PHYSICAL = "physical"      # Uses STR
    MAGIC = "magic"            # Uses MAG
    HEALING = "healing"        # Restores HP
    SUPPORT = "support"        # Buffs/utilities
    DEBUFF = "debuff"          # Debuffs enemies
    STATUS = "status"          # Applies status effect


@dataclass
class Skill:
    """Single skill definition"""
    skill_id: str
    name: str
    description: str
    skill_type: SkillType

    # Unlock conditions
    class_required: str           # Which class learns this (NEW historical name)
    level_required: int           # Level to unlock
    unlock_type: str              # "level", "fusion", "usage"

    # Combat properties
    dmg_stat: str                 # "strength" or "magic"
    dmg_multiplier: float         # Damage = stat × multiplier
    accuracy: int                 # 0-100% hit rate
    cooldown: int                 # Turns between uses
    range_min: int                # 1 = adjacent
    range_max: int                # Maximum range
    targets: str                  # "single", "adjacent", "line", "area"
    area_radius: int              # For area attacks

    # Typing — NEW. Hooks into weapons.py / elements.py matchup charts.
    weapon_type: Optional[WeaponType] = None
    element: Optional[Element] = None         # Only set for magic (Tome) skills

    # Special effects
    status_effect: Optional[str] = None  # Applies status (poison, freeze, etc)
    status_duration: int = 0      # Turns status lasts
    healing_amount: Optional[int] = None  # For healing skills
    crit_chance: int = 0          # Additional crit bonus
    cost: Optional[int] = None    # Resource cost (MP, stamina, etc)

    # Fusion information
    fusion_recipes: list[tuple[str, str]] = None  # [(skill1, skill2), ...]

    # Migration — NEW. Old class string, kept so old saves keyed to the
    # pre-rename class names don't silently break.
    class_required_legacy: Optional[str] = None


# ═══════════════════════════════════════════════════════════════════════════
# CAVALIER ABILITIES (was Swordmaster) — Elena, Victor — Sword
# ═══════════════════════════════════════════════════════════════════════════

SWORD_SLASH = Skill(
    skill_id="sword_slash",
    name="Sword Slash",
    description="Basic sword attack",
    skill_type=SkillType.PHYSICAL,
    class_required="cavalier",
    class_required_legacy="swordmaster",
    level_required=1,
    unlock_type="default",
    dmg_stat="strength",
    dmg_multiplier=1.0,
    accuracy=100,
    cooldown=0,
    range_min=1,
    range_max=1,
    targets="single",
    area_radius=0,
    weapon_type=WeaponType.SWORD,
)

PARRY = Skill(
    skill_id="parry",
    name="Parry",
    description="Defensive stance - next turn block 50% of damage",
    skill_type=SkillType.SUPPORT,
    class_required="cavalier",
    class_required_legacy="swordmaster",
    level_required=3,
    unlock_type="level",
    dmg_stat="strength",
    dmg_multiplier=0,
    accuracy=100,
    cooldown=2,
    range_min=0,
    range_max=0,
    targets="self",
    area_radius=0,
    weapon_type=WeaponType.SWORD,
)

BLADE_STORM = Skill(
    skill_id="blade_storm",
    name="Blade Storm",
    description="Attack all adjacent squares",
    skill_type=SkillType.PHYSICAL,
    class_required="cavalier",
    class_required_legacy="swordmaster",
    level_required=5,
    unlock_type="level",
    dmg_stat="strength",
    dmg_multiplier=0.8,
    accuracy=95,
    cooldown=3,
    range_min=1,
    range_max=1,
    targets="adjacent",
    area_radius=0,
    crit_chance=5,
    weapon_type=WeaponType.SWORD,
)

CLEAVE = Skill(
    skill_id="cleave",
    name="Cleave",
    description="Heavy strike that breaks armor",
    skill_type=SkillType.PHYSICAL,
    class_required="cavalier",
    class_required_legacy="swordmaster",
    level_required=10,
    unlock_type="level",
    dmg_stat="strength",
    dmg_multiplier=1.3,
    accuracy=85,
    cooldown=2,
    range_min=1,
    range_max=1,
    targets="single",
    area_radius=0,
    crit_chance=10,
    weapon_type=WeaponType.SWORD,
)

SWORDSONG = Skill(
    skill_id="swordsong",
    name="Swordsong",
    description="Legendary technique - massive damage",
    skill_type=SkillType.PHYSICAL,
    class_required="cavalier",
    class_required_legacy="swordmaster",
    level_required=15,
    unlock_type="level",
    dmg_stat="strength",
    dmg_multiplier=1.8,
    accuracy=90,
    cooldown=4,
    range_min=1,
    range_max=1,
    targets="single",
    area_radius=0,
    crit_chance=20,
    weapon_type=WeaponType.SWORD,
)

# ═══════════════════════════════════════════════════════════════════════════
# YEOMAN ABILITIES (was Archer) — Aria, Cole — Bow
# ═══════════════════════════════════════════════════════════════════════════

ARROW_SHOT = Skill(
    skill_id="arrow_shot",
    name="Arrow Shot",
    description="Basic ranged attack",
    skill_type=SkillType.PHYSICAL,
    class_required="yeoman",
    class_required_legacy="archer",
    level_required=1,
    unlock_type="default",
    dmg_stat="strength",
    dmg_multiplier=0.9,
    accuracy=90,
    cooldown=0,
    range_min=2,
    range_max=5,
    targets="single",
    area_radius=0,
    weapon_type=WeaponType.BOW,
)

PIERCING_SHOT = Skill(
    skill_id="piercing_shot",
    name="Piercing Shot",
    description="Arrow ignores half of target's defense",
    skill_type=SkillType.PHYSICAL,
    class_required="yeoman",
    class_required_legacy="archer",
    level_required=5,
    unlock_type="level",
    dmg_stat="strength",
    dmg_multiplier=1.1,
    accuracy=85,
    cooldown=2,
    range_min=2,
    range_max=6,
    targets="single",
    area_radius=0,
    crit_chance=5,
    weapon_type=WeaponType.BOW,
)

VOLLEY = Skill(
    skill_id="volley",
    name="Volley",
    description="Shoot arrows in a cone",
    skill_type=SkillType.PHYSICAL,
    class_required="yeoman",
    class_required_legacy="archer",
    level_required=10,
    unlock_type="level",
    dmg_stat="strength",
    dmg_multiplier=0.7,
    accuracy=75,
    cooldown=3,
    range_min=3,
    range_max=5,
    targets="area",
    area_radius=2,
    weapon_type=WeaponType.BOW,
)

# ═══════════════════════════════════════════════════════════════════════════
# THAUMATURGE ABILITIES (was Mage) — Theron, Ysolde, Osgood, Merrow, Bertram — Tome
# ═══════════════════════════════════════════════════════════════════════════

FIRE = Skill(
    skill_id="fire",
    name="Fire",
    description="Basic fire spell",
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
    range_max=4,
    targets="single",
    area_radius=0,
    cost=3,
    weapon_type=WeaponType.TOME,
    element=Element.FIRE,
)

FIREBALL = Skill(
    skill_id="fireball",
    name="Fireball",
    description="Fire spell that hits area",
    skill_type=SkillType.MAGIC,
    class_required="thaumaturge",
    class_required_legacy="mage",
    level_required=5,
    unlock_type="level",
    dmg_stat="magic",
    dmg_multiplier=0.9,
    accuracy=85,
    cooldown=2,
    range_min=2,
    range_max=4,
    targets="area",
    area_radius=1,
    cost=5,
    weapon_type=WeaponType.TOME,
    element=Element.FIRE,
)

INFERNO = Skill(
    skill_id="inferno",
    name="Inferno",
    description="Massive fire spell with burn effect",
    skill_type=SkillType.MAGIC,
    class_required="thaumaturge",
    class_required_legacy="mage",
    level_required=10,
    unlock_type="level",
    dmg_stat="magic",
    dmg_multiplier=1.4,
    accuracy=80,
    cooldown=3,
    range_min=2,
    range_max=5,
    targets="area",
    area_radius=2,
    status_effect="burn",
    status_duration=3,
    cost=7,
    weapon_type=WeaponType.TOME,
    element=Element.FIRE,
)

WIND = Skill(
    skill_id="wind",
    name="Wind",
    description="Basic wind spell",
    skill_type=SkillType.MAGIC,
    class_required="thaumaturge",
    class_required_legacy="mage",
    level_required=1,
    unlock_type="default",
    dmg_stat="magic",
    dmg_multiplier=0.8,
    accuracy=100,
    cooldown=0,
    range_min=1,
    range_max=6,
    targets="single",
    area_radius=0,
    cost=2,
    weapon_type=WeaponType.TOME,
    element=Element.WIND,
)

WATER = Skill(
    skill_id="water",                       # was "lightning"
    name="Water",                           # was "Lightning"
    description="Rushing water attack that can chill and slow",
    skill_type=SkillType.MAGIC,
    class_required="savant",                # unchanged mapping — this was
    class_required_legacy="sage",           # a Sage skill, not a Mage one,
    level_required=10,                      # in the original file; preserved.
    unlock_type="level",
    dmg_stat="magic",
    dmg_multiplier=1.2,
    accuracy=80,
    cooldown=2,
    range_min=1,
    range_max=5,
    targets="single",
    area_radius=0,
    status_effect="slow",                   # was "paralysis" — kept the spirit
    status_duration=2,                      # (crowd control) but "slow" reads
    cost=6,                                 # better for water than electricity's
    weapon_type=WeaponType.TOME,            # paralysis effect did.
    element=Element.WATER,
)

EARTH = Skill(
    skill_id="earth",
    name="Earth",
    description="Elemental earth spike — NEW, previously had no real skill data",
    skill_type=SkillType.MAGIC,
    class_required="thaumaturge",
    level_required=1,
    unlock_type="default",
    dmg_stat="magic",
    dmg_multiplier=1.1,
    accuracy=85,
    cooldown=0,
    range_min=1,
    range_max=3,
    targets="single",
    area_radius=0,
    cost=3,
    weapon_type=WeaponType.TOME,
    element=Element.EARTH,
)

DARK_BOLT = Skill(
    skill_id="dark_bolt",
    name="Dark Bolt",
    description="Bolt of corrupting shadow magic — NEW, Warlock/Necromancer path",
    skill_type=SkillType.MAGIC,
    class_required="thaumaturge",
    level_required=3,
    unlock_type="level",
    dmg_stat="magic",
    dmg_multiplier=1.1,
    accuracy=85,
    cooldown=0,
    range_min=1,
    range_max=4,
    targets="single",
    area_radius=0,
    status_effect="curse",
    status_duration=2,
    cost=5,
    weapon_type=WeaponType.TOME,
    element=Element.DARK,
)

# ═══════════════════════════════════════════════════════════════════════════
# CHAPLAIN ABILITIES (was Cleric) — Lyra, Iris — Staff (+ Light Tome)
# ═══════════════════════════════════════════════════════════════════════════

HEAL = Skill(
    skill_id="heal",
    name="Heal",
    description="Restore 25 HP to target",
    skill_type=SkillType.HEALING,
    class_required="chaplain",
    class_required_legacy="cleric",
    level_required=1,
    unlock_type="default",
    dmg_stat="magic",
    dmg_multiplier=0,
    accuracy=100,
    cooldown=1,
    range_min=1,
    range_max=3,
    targets="single",
    area_radius=0,
    healing_amount=25,
    cost=3,
    weapon_type=WeaponType.STAFF,
)

MEND = Skill(
    skill_id="mend",
    name="Mend",
    description="Restore 50 HP to target",
    skill_type=SkillType.HEALING,
    class_required="chaplain",
    class_required_legacy="cleric",
    level_required=5,
    unlock_type="level",
    dmg_stat="magic",
    dmg_multiplier=0,
    accuracy=100,
    cooldown=2,
    range_min=1,
    range_max=4,
    targets="single",
    area_radius=0,
    healing_amount=50,
    cost=5,
    weapon_type=WeaponType.STAFF,
)

RECOVER = Skill(
    skill_id="recover",
    name="Recover",
    description="Full heal but consumes a turn",
    skill_type=SkillType.HEALING,
    class_required="chaplain",
    class_required_legacy="cleric",
    level_required=10,
    unlock_type="level",
    dmg_stat="magic",
    dmg_multiplier=0,
    accuracy=100,
    cooldown=3,
    range_min=1,
    range_max=5,
    targets="single",
    area_radius=0,
    healing_amount=100,
    cost=8,
    weapon_type=WeaponType.STAFF,
)

FORTIFY = Skill(
    skill_id="fortify",
    name="Fortify",
    description="Heal all adjacent allies",
    skill_type=SkillType.HEALING,
    class_required="savant",
    class_required_legacy="sage",
    level_required=10,
    unlock_type="level",
    dmg_stat="magic",
    dmg_multiplier=0,
    accuracy=100,
    cooldown=2,
    range_min=0,
    range_max=1,
    targets="adjacent",
    area_radius=0,
    healing_amount=30,
    cost=6,
    weapon_type=WeaponType.STAFF,
)

LIGHT_RAY = Skill(
    skill_id="light_ray",
    name="Light Ray",
    description="Beam of sanctified light — NEW, Illuminator/Oracle path",
    skill_type=SkillType.MAGIC,
    class_required="chaplain",
    level_required=5,
    unlock_type="level",
    dmg_stat="magic",
    dmg_multiplier=1.0,
    accuracy=95,
    cooldown=1,
    range_min=1,
    range_max=3,
    targets="single",
    area_radius=0,
    cost=4,
    weapon_type=WeaponType.TOME,
    element=Element.LIGHT,
)

# ═══════════════════════════════════════════════════════════════════════════
# TEMPLAR ABILITIES (was Paladin) — Marcus, Vera — Lance (+ Holy Tome)
# ═══════════════════════════════════════════════════════════════════════════

LANCE_THRUST = Skill(
    skill_id="lance_thrust",
    name="Lance Thrust",
    description="Basic lance attack",
    skill_type=SkillType.PHYSICAL,
    class_required="templar",
    class_required_legacy="paladin",
    level_required=1,
    unlock_type="default",
    dmg_stat="strength",
    dmg_multiplier=1.0,
    accuracy=95,
    cooldown=0,
    range_min=1,
    range_max=1,
    targets="single",
    area_radius=0,
    weapon_type=WeaponType.LANCE,
)

HOLY_LIGHT = Skill(
    skill_id="holy_light",
    name="Holy Light",
    description="Divine magic attack",
    skill_type=SkillType.MAGIC,
    class_required="templar",
    class_required_legacy="paladin",
    level_required=5,
    unlock_type="level",
    dmg_stat="magic",
    dmg_multiplier=1.1,
    accuracy=90,
    cooldown=2,
    range_min=1,
    range_max=3,
    targets="single",
    area_radius=0,
    cost=4,
    weapon_type=WeaponType.TOME,
    element=Element.LIGHT,
)

PROTECTION = Skill(
    skill_id="protection",
    name="Protection",
    description="Grant ally +3 defense for 2 turns",
    skill_type=SkillType.SUPPORT,
    class_required="templar",
    class_required_legacy="paladin",
    level_required=10,
    unlock_type="level",
    dmg_stat="magic",
    dmg_multiplier=0,
    accuracy=100,
    cooldown=2,
    range_min=1,
    range_max=4,
    targets="single",
    area_radius=0,
    cost=4,
    weapon_type=WeaponType.LANCE,
)

# ═══════════════════════════════════════════════════════════════════════════
# FOOTPAD ABILITIES (was Rogue) — Kael, Senna — Dagger
# ═══════════════════════════════════════════════════════════════════════════

DAGGER_STRIKE = Skill(
    skill_id="dagger_strike",
    name="Dagger Strike",
    description="Quick dagger attack with high accuracy",
    skill_type=SkillType.PHYSICAL,
    class_required="footpad",
    class_required_legacy="rogue",
    level_required=1,
    unlock_type="default",
    dmg_stat="strength",
    dmg_multiplier=0.7,
    accuracy=100,
    cooldown=0,
    range_min=1,
    range_max=1,
    targets="single",
    area_radius=0,
    weapon_type=WeaponType.DAGGER,     # was implicitly untyped — DAGGER
)                                       # didn't exist as a WeaponType before

BACKSTAB = Skill(
    skill_id="backstab",
    name="Backstab",
    description="Attack from behind - double damage",
    skill_type=SkillType.PHYSICAL,
    class_required="footpad",
    class_required_legacy="rogue",
    level_required=5,
    unlock_type="level",
    dmg_stat="strength",
    dmg_multiplier=1.4,
    accuracy=85,
    cooldown=2,
    range_min=1,
    range_max=1,
    targets="single",
    area_radius=0,
    crit_chance=15,
    weapon_type=WeaponType.DAGGER,
)

STEAL = Skill(
    skill_id="steal",
    name="Steal",
    description="Attempt to steal item from enemy",
    skill_type=SkillType.SUPPORT,
    class_required="footpad",
    class_required_legacy="rogue",
    level_required=3,
    unlock_type="level",
    dmg_stat="skill",
    dmg_multiplier=0,
    accuracy=70,
    cooldown=1,
    range_min=1,
    range_max=1,
    targets="single",
    area_radius=0,
    weapon_type=WeaponType.DAGGER,
)

# ═══════════════════════════════════════════════════════════════════════════
# MAN-AT-ARMS ABILITIES (was Knight) — Garrett, Dimitri — Axe
# NEW — this class had ZERO skills anywhere in the original file.
# ═══════════════════════════════════════════════════════════════════════════

AXE_CLEAVE = Skill(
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

SHIELD_WALL = Skill(
    skill_id="shield_wall",
    name="Shield Wall",
    description="Self buff: +3 defense for 2 turns",
    skill_type=SkillType.SUPPORT,
    class_required="man_at_arms",
    class_required_legacy="knight",
    level_required=3,
    unlock_type="level",
    dmg_stat="strength",
    dmg_multiplier=0,
    accuracy=100,
    cooldown=3,
    range_min=0,
    range_max=0,
    targets="self",
    area_radius=0,
    weapon_type=WeaponType.AXE,
)

GUARD_STANCE = Skill(
    skill_id="guard_stance",
    name="Guard Stance",
    description="Redirect one adjacent ally's incoming attack to self, once per battle",
    skill_type=SkillType.SUPPORT,
    class_required="man_at_arms",
    class_required_legacy="knight",
    level_required=5,
    unlock_type="level",
    dmg_stat="strength",
    dmg_multiplier=0,
    accuracy=100,
    cooldown=0,
    range_min=0,
    range_max=1,
    targets="adjacent",
    area_radius=0,
    weapon_type=WeaponType.AXE,
)

# ═══════════════════════════════════════════════════════════════════════════
# ARTIFICER ABILITIES — Percival, Hilde — Hammer
# NEW CLASS — fills the Hammer weapon-type gap.
# ═══════════════════════════════════════════════════════════════════════════

HAMMER_STRIKE = Skill(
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

FORGE_MEND = Skill(
    skill_id="forge_mend",
    name="Forge Mend",
    description="Field-repair a damaged weapon, restoring some uses",
    skill_type=SkillType.SUPPORT,
    class_required="artificer",
    level_required=5,
    unlock_type="level",
    dmg_stat="strength",
    dmg_multiplier=0,
    accuracy=100,
    cooldown=4,
    range_min=1,
    range_max=1,
    targets="single",
    area_radius=0,
    weapon_type=WeaponType.HAMMER,
)

WARDING_BLOW = Skill(
    skill_id="warding_blow",
    name="Warding Blow",
    description="Hammer strike that also grants self a minor protective ward",
    skill_type=SkillType.PHYSICAL,
    class_required="artificer",
    level_required=10,
    unlock_type="level",
    dmg_stat="strength",
    dmg_multiplier=1.3,
    accuracy=75,
    cooldown=2,
    range_min=1,
    range_max=1,
    targets="single",
    area_radius=0,
    weapon_type=WeaponType.HAMMER,
)

# ═══════════════════════════════════════════════════════════════════════════
# SKILL DATABASE AND FUSION RECIPES
# ═══════════════════════════════════════════════════════════════════════════

SKILLS = {
    # Cavalier (was Swordmaster)
    "sword_slash": SWORD_SLASH,
    "parry": PARRY,
    "blade_storm": BLADE_STORM,
    "cleave": CLEAVE,
    "swordsong": SWORDSONG,

    # Yeoman (was Archer)
    "arrow_shot": ARROW_SHOT,
    "piercing_shot": PIERCING_SHOT,
    "volley": VOLLEY,

    # Thaumaturge (was Mage)
    "fire": FIRE,
    "fireball": FIREBALL,
    "inferno": INFERNO,
    "wind": WIND,
    "water": WATER,          # was "lightning"
    "earth": EARTH,           # NEW
    "dark_bolt": DARK_BOLT,   # NEW

    # Chaplain (was Cleric)
    "heal": HEAL,
    "mend": MEND,
    "recover": RECOVER,
    "light_ray": LIGHT_RAY,   # NEW

    # Savant (was Sage)
    "fortify": FORTIFY,

    # Templar (was Paladin)
    "lance_thrust": LANCE_THRUST,
    "holy_light": HOLY_LIGHT,
    "protection": PROTECTION,

    # Footpad (was Rogue)
    "dagger_strike": DAGGER_STRIKE,
    "backstab": BACKSTAB,
    "steal": STEAL,

    # Man-at-Arms (was Knight) — NEW, previously empty
    "axe_cleave": AXE_CLEAVE,
    "shield_wall": SHIELD_WALL,
    "guard_stance": GUARD_STANCE,

    # Artificer — NEW class
    "hammer_strike": HAMMER_STRIKE,
    "forge_mend": FORGE_MEND,
    "warding_blow": WARDING_BLOW,
}

# Fusion recipes: When player uses skill1 followed by skill2, unlock new skill
FUSION_RECIPES = {
    ("fire", "wind"): "wildfire",       # Fire + Wind = Wildfire
    ("fire", "water"): "inferno",       # was ("fire", "lightning") = Inferno (enhance)
    ("heal", "protection"): "sanctuary", # Heal + Protection = Create safe zone
    ("blade_storm", "parry"): "dance",  # Blade Storm + Parry = Dance (evasion skill)
}

# Usage-based unlocks: Use skill N times to unlock new variant
USAGE_UNLOCKS = {
    "fire": {20: "fireball", 40: "inferno"},  # Use fire 20x to unlock fireball
    "sword_slash": {15: "cleave", 30: "swordsong"},
    "heal": {25: "mend", 50: "recover"},
}


def get_skill(skill_id: str) -> Optional[Skill]:
    """Get skill definition by ID"""
    return SKILLS.get(skill_id)


def get_class_skills(class_name: str) -> dict[str, Skill]:
    """Get all skills available for a class. Accepts either the new
    historical class name or the legacy pre-rename name."""
    return {
        skill_id: skill for skill_id, skill in SKILLS.items()
        if skill.class_required == class_name or skill.class_required_legacy == class_name
    }


def get_fusion_result(skill1_id: str, skill2_id: str) -> Optional[str]:
    """Check if fusion of two skills creates new skill"""
    key = tuple(sorted([skill1_id, skill2_id]))
    return FUSION_RECIPES.get(key)


def get_unlocks_for_skill(skill_id: str, usage_count: int) -> list[str]:
    """Get unlocked skills based on usage"""
    unlocks = []
    if skill_id in USAGE_UNLOCKS:
        for threshold, unlock_skill_id in USAGE_UNLOCKS[skill_id].items():
            if usage_count >= threshold:
                unlocks.append(unlock_skill_id)
    return unlocks
