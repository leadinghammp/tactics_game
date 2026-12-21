"""Unit definition, level up, EXP, support, weapon ranks, family tree, skills."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional
from enum import Enum
import random


class DamageType(Enum):
    PHYSICAL = "physical"
    MAGIC = "magic"
    SIEGE = "siege"


@dataclass
class CombatRecord:
    opponent_uid: int
    opponent_name: str
    chapter: int
    attacker: bool
    damage_dealt: int
    damage_taken: int
    result: str  # "kill", "defeat", "draw"


@dataclass
class FamilyNode:
    uid: int
    parent_uids: list[int] = field(default_factory=list)
    child_uids: list[int] = field(default_factory=list)
    spouse_uid: int | None = None
    siblings: list[int] = field(default_factory=list)


@dataclass
class Background:
    origin: str
    motivation: str
    secret: str
    full_bio: str


@dataclass
class SupportTier:
    uid_other: int
    tier: int
    seen: bool = False
    dialogue_pool: list[str] = field(default_factory=list)


@dataclass
class Supply:
    amount: int = 100
    max: int = 100


@dataclass
class LearnedSkill:
    """Track learned skills with cooldown state"""
    skill_id: str
    level_learned: int
    cooldown: int = 0
    max_cooldown: int = 3


@dataclass
class Unit:
    """
    Main unit definition combining combat, progression, relationships, and skills.
    
    Stats represent both base values and effective values (after equipment/buffs).
    Skills are managed through skill_ids (learned) and equipped_skill_id (active slot).
    """
    
    # ─── Identity & Position ───
    uid: int
    name: str
    unit_class: str
    team: str              # "player" or "enemy"
    x: int
    y: int

    # ─── Progression (non-default part) ───
    level: int

    # ─── Base Stats ───
    # FIXED — this whole block was declared after `exp: int = 0` below,
    # which is a real TypeError: non-default fields can't follow a
    # default field. Moved up; no behavior change otherwise.
    hp: int
    max_hp: int
    strength: int
    magic: int
    skill: int
    speed: int
    luck: int
    defence: int
    resistance: int

    # ─── Progression (defaulted part) ───
    exp: int = 0
    is_alive: bool = True
    moved: bool = False
    attacked: bool = False

    # ─── Equipment & Inventory ───
    inventory: list[dict] = field(default_factory=list)
    equipped: int = 0      # Index into inventory
    
    # ─── Status & Conditions ───
    status: str | None = None  # "poisoned", "silenced", "broken", etc.
    passive_used: dict[str, bool] = field(default_factory=dict)
    chapter_fallen: int | None = None
    
    # ─── Relationships ───
    background: Background | None = None
    family: FamilyNode = field(default_factory=lambda: FamilyNode(uid=0))
    combat_history: list[CombatRecord] = field(default_factory=list)
    support_points: dict[int, int] = field(default_factory=dict)
    support_tiers: dict[int, SupportTier] = field(default_factory=dict)
    weapon_ranks: dict[str, str] = field(default_factory=dict)
    
    # ─── Resources ───
    supply: Supply = field(default_factory=lambda: Supply(amount=100))
    
    # ─── Skill System ───
    skill_ids: list[str] = field(default_factory=list)         # All learned skills
    equipped_skill_id: str | None = None                        # Currently equipped slot
    learned_skills: list[LearnedSkill] = field(default_factory=list)
    promotion_level: int = 0                                    # 0=base, 1+=promoted
    promoted_class: str | None = None

    # ─── Properties ───
    
    @property
    def weapon(self) -> dict | None:
        """Get equipped weapon from inventory"""
        if 0 <= self.equipped < len(self.inventory):
            return self.inventory[self.equipped]
        return None

    @property
    def is_done(self) -> bool:
        """Check if unit has acted this turn (moved & attacked)"""
        return self.moved and self.attacked

    # ─── Combat Stat Calculations ───
    
    def effective_atk(self) -> int:
        """Calculate attack power (STR + weapon might)"""
        base = self.strength + (self.weapon.get("might", 0) if self.weapon else 0)
        return max(0, base)

    def effective_def(self, physical: bool = True) -> int:
        """Calculate effective defense (DEF or RES based on damage type)"""
        stat = self.defence if physical else self.resistance
        return max(0, stat)

    def hit_rate(self) -> int:
        """Base hit chance percentage (0-99)"""
        return min(99, self.skill * 2 + (self.weapon.get("hit", 0) if self.weapon else 0))

    def avoid(self) -> int:
        """Evasion percentage"""
        return self.speed * 2 + self.luck

    def crit_rate(self) -> int:
        """Critical hit chance percentage (0-100)"""
        return max(0, self.skill // 2 + (self.weapon.get("crit", 0) if self.weapon else 0))

    def crit_avoid(self) -> int:
        """Critical avoidance percentage"""
        return self.luck

    def can_double(self, target: Unit) -> bool:
        """Check if unit can double attack (speed + CON vs weight)"""
        spd_diff = self.speed - target.speed
        weight = self.weapon.get("weight", 0) if self.weapon else 0
        con = 5  # Constitution (simplified)
        return spd_diff + con >= weight

    # ─── Progression ───
    
    def gain_exp(self, amount: int) -> list[str]:
        """Gain experience and check for level up"""
        messages = []
        self.exp += amount
        messages.append(f"{self.name} gained {amount} EXP")

        if self.exp >= 100:
            messages.extend(self.level_up())

        return messages

    def level_up(self) -> list[str]:
        """
        Level up: apply stat growths and check skill unlocks.
        - Level 5: unlock unique skill
        - Level 10: unlock first equippable skill
        - Level 15+: unlock second equippable skill (if promoted)
        """
        self.level += 1
        self.exp = 0
        messages = [f"{self.name} reached level {self.level}!"]
        
        # Apply growth rates from class
        # FIXED — see class_growths.py for why this is a new formula-driven
        # module rather than a recovered `core.unit_classes.CLASS_GROWTHS`.
        from class_growths import get_growths
        growths = get_growths(self.unit_class)
        
        new_skills = []
        for stat, growth_pct in growths.items():
            if random.randint(1, 100) <= growth_pct:
                if stat == "hp":
                    self.max_hp += 1
                    self.hp = min(self.max_hp, self.hp + 1)
                elif stat == "str":
                    self.strength += 1
                elif stat == "mag":
                    self.magic += 1
                elif stat == "skl":
                    self.skill += 1
                elif stat == "spd":
                    self.speed += 1
                elif stat == "lck":
                    self.luck += 1
                elif stat == "def":
                    self.defence += 1
                elif stat == "res":
                    self.resistance += 1
        
        # Check skill unlocks
        if self.level == 5:
            unique_id = self._get_unique_skill_id()
            if unique_id and self.learn_skill(unique_id):
                new_skills.append(self._get_skill_name(unique_id))
        
        elif self.level == 10:
            equip1_id = self._get_equippable_1_id()
            if equip1_id and self.learn_skill(equip1_id):
                new_skills.append(self._get_skill_name(equip1_id))
        
        elif self.level == 15 and self.promotion_level > 0:
            equip2_id = self._get_equippable_2_id()
            if equip2_id and self.learn_skill(equip2_id):
                new_skills.append(self._get_skill_name(equip2_id))
        
        if new_skills:
            messages.append(f"Learned: {', '.join(new_skills)}")
        
        return messages

    # ─── Skill Management ───
    
    def learn_skill(self, skill_id: str) -> bool:
        """Learn a skill (if not already known)"""
        if skill_id in self.skill_ids:
            return False
        self.skill_ids.append(skill_id)
        self.learned_skills.append(LearnedSkill(
            skill_id=skill_id,
            level_learned=self.level
        ))
        return True

    def has_skill(self, skill_id: str) -> bool:
        """Check if unit knows skill"""
        return skill_id in self.skill_ids

    def get_equipped_skill(self) -> dict | None:
        """Get currently equipped skill data"""
        if not self.equipped_skill_id or self.equipped_skill_id not in self.skill_ids:
            return None
        # FIXED — stale TODO: skills.py's SKILLS dict has existed the
        # whole time this said "when SKILLS dict is available"; nobody
        # revisited this stub after it was built. Local import to avoid a
        # circular import at module load time (skills.py doesn't import
        # units.py, so this is safe, just deferred for cleanliness).
        from skills import SKILLS
        return SKILLS.get(self.equipped_skill_id)

    def equip_skill(self, skill_id: str) -> bool:
        """Equip an equippable skill to active slot"""
        if skill_id not in self.skill_ids:
            return False
        self.equipped_skill_id = skill_id
        return True

    def _get_unique_skill_id(self) -> str | None:
        """Get unique skill ID for this unit (unit-specific, not class-based)"""
        # TODO: Implement based on unit/class mapping
        # Example: if self.unit_class == "Hero" and self.name == "Elena": return "unique_elena_sword_of_light"
        return None

    def _get_equippable_1_id(self) -> str | None:
        """Get first equippable skill ID (learned at level 10)"""
        # TODO: Implement based on unit/class mapping
        return None

    def _get_equippable_2_id(self) -> str | None:
        """Get second equippable skill ID (learned at level 15, post-promotion)"""
        # TODO: Implement based on unit/class mapping
        return None

    def _get_skill_name(self, skill_id: str) -> str:
        """Get skill display name"""
        # TODO: Get from SKILLS dict
        return skill_id

    # ─── Combat History ───
    
    def record_combat(self, opp: Unit, chapter: int, attacker: bool, 
                      dmg_dealt: int, dmg_taken: int, result: str) -> None:
        """Record combat statistics for stat screen"""
        self.combat_history.append(CombatRecord(
            opponent_uid=opp.uid,
            opponent_name=opp.name,
            chapter=chapter,
            attacker=attacker,
            damage_dealt=dmg_dealt,
            damage_taken=dmg_taken,
            result=result
        ))

    def kills(self) -> int:
        """Count kills (opponent defeated while unit was attacker)"""
        return sum(1 for c in self.combat_history if c.result == "kill" and c.attacker)

    def losses(self) -> int:
        """Count losses (unit defeated in combat)"""
        return sum(1 for c in self.combat_history if c.result == "kill" and not c.attacker)

    def rivals(self) -> list[str]:
        """Get list of rival unit names"""
        return list(set(c.opponent_name for c in self.combat_history))

    # ─── Support Relationships ───
    
    def support_dialogue(self, other_uid: int, tier: int) -> str:
        """Get support dialogue for a given tier"""
        tier_data = self.support_tiers.get(other_uid)
        if tier_data and tier_data.tier == tier and tier_data.dialogue_pool:
            return tier_data.dialogue_pool[tier % len(tier_data.dialogue_pool)]
        return ""
