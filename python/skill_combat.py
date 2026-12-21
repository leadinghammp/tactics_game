"""
skill_combat.py - Actually using a unit's equipped active skill in battle.

units.py's Unit.get_equipped_skill() used to be a stub that always
returned None (a stale "# TODO: return SKILLS.get(...) when SKILLS dict is
available" -- fixed earlier this project). Fixing the stub made the data
reachable, but nothing anywhere ever *called* it to actually do something
in a fight: skills.py's rich Skill definitions (damage multipliers,
healing, status effects, per-skill cooldowns via units.py's LearnedSkill)
were entirely inert. This module is the missing consumer: it turns a
Skill definition into an actual combat or healing action, using the same
Manhattan-distance range convention combat.py already uses for weapon
range, so a skill's range_min/range_max behaves consistently with how
melee/ranged weapons already work.

Deliberately simpler than combat.py's full resolve_combat(): no weapon
triangle, no elemental matchup, no counterattacks, no doubling. Skills are
a secondary, more limited action layer on top of the primary weapon-combat
system, not a replacement for it.
"""
from __future__ import annotations
import random
from typing import Optional

from skills import Skill, SkillType
from units import Unit
import status_effects
from combat import combat_exp


def in_skill_range(user: Unit, target: Unit, skill: Skill) -> bool:
    dist = abs(user.x - target.x) + abs(user.y - target.y)
    return skill.range_min <= dist <= skill.range_max


def can_use_skill(unit: Unit) -> tuple[Optional[Skill], str]:
    """(skill, reason). skill is None if there's nothing usable right now
    (no skill equipped, or it's on cooldown) -- reason explains why."""
    skill = unit.get_equipped_skill()
    if skill is None:
        return None, "No skill equipped"
    if status_effects.blocks_magic(unit):
        return None, f"{unit.name} is silenced"
    learned = next((ls for ls in unit.learned_skills if ls.skill_id == skill.skill_id), None)
    if learned and learned.cooldown > 0:
        return None, f"{skill.name} is on cooldown ({learned.cooldown} turns left)"
    return skill, ""


def use_skill(user: Unit, target: Unit, skill: Skill, chapter: int = 1) -> dict:
    """Apply `skill` from `user` to `target`. Returns a result dict:
    {"success": bool, "log": list[str], "amount": int, "killed": bool,
    "exp": int} -- `amount` is damage dealt or HP healed, 0 on a
    miss/failure; `exp` is what the user earned (the caller applies it).
    Uses the same EXP rule as weapon combat (combat.combat_exp), and a
    flat 10 for a heal that restored HP, matching staff healing. Sets the skill's
    cooldown on `user.learned_skills` regardless of hit/miss (using the
    skill costs the turn either way, same convention combat.py's own
    attacks use — a miss still spends the action).

    `chapter` is threaded through to match combat.py's resolve_combat()
    death bookkeeping exactly (Unit.is_alive/chapter_fallen) -- a unit a
    skill kills needs to be exactly as "dead" (permadeath-eligible, absent
    from the next chapter) as one a normal attack kills. See combat.py's
    own comment on chapter_fallen for why that field matters.
    """
    log = []
    if not in_skill_range(user, target, skill):
        return {"success": False, "log": [f"{target.name} is out of range for {skill.name}"],
                "amount": 0, "killed": False, "exp": 0}

    _set_cooldown(user, skill)

    if skill.skill_type == SkillType.HEALING:
        amount = skill.healing_amount or 0
        before = target.hp
        target.hp = min(target.max_hp, target.hp + amount)
        healed = target.hp - before
        log.append(f"{user.name} uses {skill.name} on {target.name}, restoring {healed} HP")
        return {"success": True, "log": log, "amount": healed, "killed": False,
                "exp": 10 if healed > 0 else 0}

    # Physical/Magic/Debuff/Status all resolve as an accuracy check then
    # (for damage-capable types) a hit.
    roll = random.randint(1, 100)
    if roll > skill.accuracy:
        log.append(f"{user.name} uses {skill.name} on {target.name} — it misses!")
        return {"success": False, "log": log, "amount": 0, "killed": False,
                "exp": combat_exp(user, target, False, False)}

    amount = 0
    if skill.skill_type in (SkillType.PHYSICAL, SkillType.MAGIC):
        stat_value = user.stat(skill.dmg_stat) if hasattr(user, skill.dmg_stat) else 0
        mitigation = target.effective_def(physical=(skill.dmg_stat != "magic"))
        amount = max(1, round(stat_value * skill.dmg_multiplier) - mitigation)
        target.hp = max(0, target.hp - amount)
        log.append(f"{user.name} uses {skill.name} on {target.name} for {amount} damage")
        if target.hp <= 0:
            target.is_alive = False
            if target.chapter_fallen is None:
                target.chapter_fallen = chapter
            log.append(f"{target.name} was defeated.")

    killed = target.hp <= 0
    if skill.status_effect and not killed:
        status_effects.apply_status(target, skill.status_effect, skill.status_duration)
        log.append(f"{target.name} is afflicted with {skill.status_effect} "
                   f"({target.status_turns} turns)")

    return {"success": True, "log": log, "amount": amount, "killed": killed,
            "exp": combat_exp(user, target, killed, amount > 0)}


def _set_cooldown(user: Unit, skill: Skill) -> None:
    learned = next((ls for ls in user.learned_skills if ls.skill_id == skill.skill_id), None)
    if learned:
        learned.cooldown = learned.max_cooldown


def tick_cooldowns(units: list[Unit]) -> None:
    """Reduce every learned skill's cooldown by 1 (floored at 0) for every
    unit in `units`. Call once per full turn cycle (see tactics_mode.py's
    _end_turn()) -- previously nothing anywhere ever decremented
    LearnedSkill.cooldown, so a skill that had a cooldown would have
    stayed on cooldown forever the moment cooldowns started being set at
    all (see use_skill()'s _set_cooldown()).
    """
    for unit in units:
        for learned in unit.learned_skills:
            if learned.cooldown > 0:
                learned.cooldown -= 1
