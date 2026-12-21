"""
Combat resolution system: weapon pentagon, elemental matchups,
hit/damage/crit calculations, passive skills, exchange resolution,
and EXP distribution.

CORRECTED: this file was still running the original 3-type
Sword/Axe/Lance triangle (with a blanket "magic beats all physical"
rule) and had never been connected to the 5-type pentagon
(weapons.py) or the 6-element team-cycle chart (elements.py) that
the rest of the project now uses. Combat itself was completely
disconnected from both systems until this fix.
"""
from __future__ import annotations
import random
from typing import TYPE_CHECKING

from weapons import WeaponType, get_weapon_matchup, WEAPON_MATCHUP_MODIFIERS
from elements import Element, get_element_matchup, ELEMENT_MATCHUP_MODIFIERS
from support_conversations import get_support_bonuses

if TYPE_CHECKING:
    from units import Unit


# ─── Weapon Pentagon + Elemental Matchups ───
# Replaces the old 3-entry WEAPON_TRIANGLE dict (sword/axe/lance only,
# no dagger, no hammer) and the blanket WEAPON_MAGIC_PAIRS rule.

_TYPE_TO_ENUM = {
    "sword": WeaponType.SWORD,
    "axe": WeaponType.AXE,
    "hammer": WeaponType.HAMMER,
    "dagger": WeaponType.DAGGER,
    "lance": WeaponType.LANCE,
    "bow": WeaponType.BOW,
    "tome": WeaponType.TOME,
    "magic": WeaponType.TOME,   # legacy alias — old weapon dicts used "magic"
    "staff": WeaponType.STAFF,
}

_ELEMENT_STR_TO_ENUM = {e.value: e for e in Element}


def weapon_triangle_bonus(atk_weapon: dict, def_weapon: dict) -> int:
    """
    Get combat bonus: +1 (advantage), 0 (neutral), -1 (disadvantage).

    Melee types (sword/axe/hammer/dagger/lance) resolve through the
    5-type pentagon in weapons.py. Tomes resolve through the 6-element
    team-cycle in elements.py using each weapon's `element` key. A
    Tome attacking a non-Tome still gets a flat advantage, matching
    the original game's "magic beats physical" rule, since there's no
    elemental matchup to compute against a weapon with no element.
    """
    atk_enum = _TYPE_TO_ENUM.get(atk_weapon["type"].lower())
    def_enum = _TYPE_TO_ENUM.get(def_weapon["type"].lower())
    if atk_enum is None or def_enum is None:
        return 0

    if atk_enum == WeaponType.TOME and def_enum == WeaponType.TOME:
        atk_el = _ELEMENT_STR_TO_ENUM.get((atk_weapon.get("element") or "").lower())
        def_el = _ELEMENT_STR_TO_ENUM.get((def_weapon.get("element") or "").lower())
        if atk_el and def_el:
            result = get_element_matchup(atk_el, def_el)
            return {"strong": 1, "neutral": 0, "weak": -1}[result]
        return 0

    if atk_enum == WeaponType.TOME and def_enum != WeaponType.TOME:
        return 1  # magic beats non-magic — preserved from the original rule

    if def_enum == WeaponType.TOME and atk_enum != WeaponType.TOME:
        return -1  # symmetric case, previously unhandled entirely

    result = get_weapon_matchup(atk_enum, def_enum)
    return {"strong": 1, "neutral": 0, "weak": -1}[result]


# ─── Combat Forecasting ───

# ─── Support Conversation Bonuses ───
# FIX (Gap #11 finding): support conversations always defined a real
# mechanical_bonus/bonus_amount per rank (support_conversations.py), but
# nothing ever read them during combat. Confirmed directly: two otherwise-
# identical units produced byte-identical build_forecast() output with or
# without a maxed support rank between them. This section wires that data in.
#
# ASSUMPTION FLAGGED: units.py (the Unit class) is not part of this
# patch set, so the exact attribute names for "this unit's roster character
# id" and "this unit's support tiers with other units" can't be verified
# here. save_state.py confirms `Unit.support_tiers` exists as a
# dict, and its serialization code confirms each value has a `.tier` (int)
# and `.uid_other` field — that's the interface assumed below. Every lookup
# is wrapped defensively (getattr/try-except) so a mismatch here degrades to
# "no support bonus applied" rather than crashing combat. Please verify
# against the real units.py once available and adjust the id/tier
# lookups in `_achieved_support_tier()` if the attribute names differ.

# Bonus types that translate into an offensive combat forecast number.
# fire_power/wind_accuracy etc. are elemental-flavor supports with no
# distinct "elemental power" stat modeled in this forecast (that lives in
# weapons.py/elements.py's matchup tables) — approximated here as a plain
# damage/accuracy bonus rather than left doing nothing, and flagged as an
# approximation rather than a precise mechanic.
_OFFENSE_HIT_BONUS_TYPES = {"accuracy", "morale", "wind_accuracy"}
_OFFENSE_DMG_BONUS_TYPES = {"weapon_might", "fire_power"}
_OFFENSE_MAGIC_DMG_BONUS_TYPES = {"magic_power"}  # only applies if the weapon is a tome
_OFFENSE_CRIT_BONUS_TYPES = {"crit_chance"}

# Bonus types that reduce incoming damage/hit/crit against this unit.
_DEFENSE_AVOID_BONUS_TYPES = {"evasion"}
_DEFENSE_DMG_REDUCTION_TYPES = {"defense", "resistance"}
_DEFENSE_CRIT_REDUCTION_TYPES = {"crit_defense"}

# Explicitly out of scope for a single combat forecast (no HP-restoring
# action happens mid-strike in this file) — listed so they're not silently
# mistaken for "forgotten" rather than "not applicable here".
_NON_COMBAT_BONUS_TYPES = {"healing", "healing_received"}


def _achieved_support_tier(unit: "Unit", ally: "Unit") -> int:
    """
    Best-effort lookup of the support tier `unit` has reached with `ally`.

    Reads `unit.support_tiers[ally_id]` — i.e. the tier is looked up on the
    unit receiving the bonus, keyed by the supporting ally's id. This
    matches how save_state.py serializes `Unit.support_tiers` (each
    unit owns its own dict of tiers with others). If the real Unit class
    stores this bidirectionally (both units carry a mirrored entry, as
    family_relationships does per Gap #6) either side would work; this reads
    the receiving unit's copy specifically. Returns 0 (no bonus) if
    support_tiers is missing/empty/malformed, rather than raising — see the
    module-level note above on why this is defensive rather than a hard
    assumption.
    """
    tiers = getattr(unit, "support_tiers", None)
    if not tiers:
        return 0
    ally_id = getattr(ally, "character_id", None)
    if ally_id is None:
        ally_id = getattr(ally, "uid", None)
    if ally_id is None:
        return 0
    entry = tiers.get(ally_id)
    if entry is None:
        return 0
    return getattr(entry, "tier", 0) or 0


def _support_bonuses_for(unit: "Unit", supporters: "list[Unit] | None") -> list[tuple[str, int]]:
    """Collect every (mechanical_bonus, bonus_amount) `unit` currently has
    active from the given list of supporting allies (e.g. units adjacent to
    it in the current engagement). Caller is responsible for deciding who
    counts as "supporting" — this file has no battlefield/adjacency state."""
    if not supporters:
        return []
    unit_id = getattr(unit, "character_id", None)
    if unit_id is None:
        unit_id = getattr(unit, "uid", None)
    if unit_id is None:
        return []

    bonuses = []
    for ally in supporters:
        ally_id = getattr(ally, "character_id", None)
        if ally_id is None:
            ally_id = getattr(ally, "uid", None)
        if ally_id is None:
            continue
        tier = _achieved_support_tier(unit, ally)
        if tier <= 0:
            continue
        bonuses.extend(get_support_bonuses(unit_id, ally_id, tier))
    return bonuses


def _offense_support_modifiers(unit: "Unit", supporters: "list[Unit] | None",
                                is_magic_attack: bool) -> dict:
    """Sum this unit's active support bonuses into forecast-ready hit/dmg/crit deltas."""
    hit = dmg = crit = 0
    for bonus_type, amount in _support_bonuses_for(unit, supporters):
        if bonus_type in _OFFENSE_HIT_BONUS_TYPES:
            hit += amount
        elif bonus_type in _OFFENSE_DMG_BONUS_TYPES:
            dmg += amount
        elif bonus_type in _OFFENSE_MAGIC_DMG_BONUS_TYPES and is_magic_attack:
            dmg += amount
        elif bonus_type in _OFFENSE_CRIT_BONUS_TYPES:
            crit += amount
        # _DEFENSE_* and _NON_COMBAT_* types intentionally ignored here —
        # handled by _defense_support_modifiers() or not applicable.
    return {"hit": hit, "dmg": dmg, "crit": crit}


def _defense_support_modifiers(unit: "Unit", supporters: "list[Unit] | None") -> dict:
    """Sum this unit's active support bonuses into forecast-ready
    avoid/damage-reduction/crit-reduction deltas (i.e. how much harder this
    unit is to hit, hurt, or crit while defending)."""
    avoid = dmg_reduction = crit_reduction = 0
    for bonus_type, amount in _support_bonuses_for(unit, supporters):
        if bonus_type in _DEFENSE_AVOID_BONUS_TYPES:
            avoid += amount
        elif bonus_type in _DEFENSE_DMG_REDUCTION_TYPES:
            dmg_reduction += amount
        elif bonus_type in _DEFENSE_CRIT_REDUCTION_TYPES:
            crit_reduction += amount
    return {"avoid": avoid, "dmg_reduction": dmg_reduction, "crit_reduction": crit_reduction}


def build_forecast(attacker: Unit, defender: Unit,
                    def_terrain_def: int = 0, 
                    def_terrain_avo: int = 0,
                    weather_effect: dict | None = None,
                    attacker_supporters: "list[Unit] | None" = None,
                    defender_supporters: "list[Unit] | None" = None) -> dict:
    """
    Build combat forecast without resolving.
    
    Returns: {
        "hit": int (0-100),
        "dmg": int (0+),
        "crit": int (0-100),
        "dbl": bool,
        "counter": {
            "hit": int,
            "dmg": int,
            "crit": int,
            "dbl": bool,
        } or {},
        "can_counter": bool,
    }

    `attacker_supporters`/`defender_supporters` (FIX, Gap #11 finding): units
    the caller has already determined are within support range of the
    attacker/defender for this engagement (e.g. adjacent allies). This file
    has no battlefield/adjacency state of its own — same pattern as
    `def_terrain_def`/`weather_effect` above, which are also pre-resolved by
    the caller rather than computed here. Pass None/omit for no support
    bonuses (matches the previous, unwired behavior).
    """
    aw = attacker.weapon
    dw = defender.weapon
    
    if not aw:
        return {"hit": 0, "dmg": 0, "crit": 0, "dbl": False, "counter": {}, "can_counter": False}

    # Weapon triangle bonus
    wt_bonus = 0
    if dw:
        wt_bonus = weapon_triangle_bonus(aw, dw)

    # Weather effects (if applicable)
    weather_hit_mod = weather_effect.get("hit_modifier", 0) if weather_effect else 0
    weather_avoid_mod = weather_effect.get("avoid_modifier", 0) if weather_effect else 0

    # Support conversation bonuses (FIX, Gap #11 finding — previously always zero)
    atk_support = _offense_support_modifiers(attacker, attacker_supporters, aw.get("magic", False))
    dfd_support = _defense_support_modifiers(defender, defender_supporters)

    # Attacker's numbers
    atk_hit = (attacker.hit_rate() + wt_bonus * 15 + atk_support["hit"]
               - defender.avoid() - def_terrain_avo - dfd_support["avoid"]
               + weather_hit_mod - weather_avoid_mod)
    atk_dmg = max(0, attacker.effective_atk() + wt_bonus * 1 + atk_support["dmg"]
                  - defender.effective_def(not aw.get("magic", False)) 
                  - def_terrain_def - dfd_support["dmg_reduction"])
    atk_crit = max(0, attacker.crit_rate() + atk_support["crit"]
                   - defender.crit_avoid() - dfd_support["crit_reduction"])

    # Can defender counter?
    can_counter = bool(dw)
    if dw:
        dist = abs(attacker.x - defender.x) + abs(attacker.y - defender.y)
        can_counter = dw["range"][0] <= dist <= dw["range"][1]

    # Counter forecast
    counter = {}
    if can_counter and dw:
        wt_r = weapon_triangle_bonus(dw, aw)
        # Support bonuses apply symmetrically on the counter-attack: the
        # defender is now the one striking, the attacker is now defending.
        dfd_support_offense = _offense_support_modifiers(defender, defender_supporters, dw.get("magic", False))
        atk_support_defense = _defense_support_modifiers(attacker, attacker_supporters)
        counter["hit"] = max(0, defender.hit_rate() + wt_r * 15 + dfd_support_offense["hit"]
                              - attacker.avoid() - atk_support_defense["avoid"])
        counter["dmg"] = max(0, defender.effective_atk() + wt_r * 1 + dfd_support_offense["dmg"]
                             - attacker.effective_def(not dw.get("magic", False))
                             - atk_support_defense["dmg_reduction"])
        counter["crit"] = max(0, defender.crit_rate() + dfd_support_offense["crit"]
                               - attacker.crit_avoid() - atk_support_defense["crit_reduction"])
        counter["dbl"] = defender.can_double(attacker)

    return {
        "hit": max(0, min(100, atk_hit)),
        "dmg": atk_dmg,
        "crit": max(0, min(100, atk_crit)),
        "dbl": attacker.can_double(defender),
        "counter": counter,
        "can_counter": can_counter,
    }


# ─── Combat Resolution ───

def _roll_strike(atk: Unit, dfd: Unit, 
                 forecast_hit: int, forecast_dmg: int, forecast_crit: int,
                 chapter: int, result_log: list[str]) -> tuple[int, bool]:
    """
    Resolve a single strike in combat.
    
    Returns: (damage_dealt, target_still_alive)
    """
    roll = random.randint(1, 100)
    if roll > forecast_hit:
        result_log.append(f"{atk.name} missed!")
        return 0, True

    dmg = forecast_dmg
    crit = False
    crit_roll = random.randint(1, 100)
    if crit_roll <= forecast_crit:
        dmg *= 3
        crit = True
        result_log.append(f"CRITICAL HIT!")

    # Passive: Lethality (Assassin) — 10% instant KO vs non-bosses
    if atk.unit_class == "Assassin" and dfd.unit_class != "boss":
        if random.randint(1, 100) <= 10:
            dmg = dfd.hp
            result_log.append(f"Lethality!")

    # Passive: Sol (Hero) — 30% chance to recover HP equal to damage dealt
    sol_heal = 0
    if "Sol" in atk.passive_used and not atk.passive_used.get("Sol_triggered"):
        if random.randint(1, 100) <= 30:
            sol_heal = dmg
            atk.passive_used["Sol_triggered"] = True
            result_log.append(f"Sol: +{dmg} HP")

    # Apply damage
    dfd.hp = max(0, dfd.hp - dmg)
    atk.hp = min(atk.max_hp, atk.hp + sol_heal)
    
    msg = f"{atk.name} → {dfd.name}: {dmg}"
    if crit:
        msg += " (CRIT)"
    result_log.append(msg)
    
    return dmg, dfd.hp > 0


def resolve_combat(attacker: Unit, defender: Unit,
                    def_terrain_def: int = 0, 
                    def_terrain_avo: int = 0,
                    chapter: int = 1,
                    weather_effect: dict | None = None,
                    attacker_supporters: "list[Unit] | None" = None,
                    defender_supporters: "list[Unit] | None" = None) -> dict:
    """
    Execute full combat exchange with all possible strikes.
    
    Sequence:
    1. Attacker strikes
    2. If defender survives: counter (if weapon equipped and in range)
    3. If both alive: attacker double (if fast enough)
    4. If both alive: defender double counter (if fast enough)
    
    Returns: {
        "log": list[str],
        "attacker_alive": bool,
        "defender_alive": bool,
        "attacker_dmg": int,
        "defender_dmg": int,
        "exp_attacker": int,
        "exp_defender": int,
    }

    `attacker_supporters`/`defender_supporters`: same meaning as in
    `build_forecast` — pass the units within support range so the actual
    dice roll uses the same numbers as the forecast the player was shown.
    Previously this function always called `build_forecast` with no
    supporters at all, regardless of what the caller passed to the preview,
    so a forecast could show a support bonus that the real roll then
    ignored. Passing the same lists to both closes that mismatch.
    """
    fc = build_forecast(attacker, defender, def_terrain_def, def_terrain_avo, weather_effect,
                         attacker_supporters, defender_supporters)
    log = []
    a_dmg = d_dmg = 0

    if not fc or not fc.get("hit"):
        return {
            "log": [f"{attacker.name} has no weapon!"],
            "attacker_alive": True,
            "defender_alive": True,
            "attacker_dmg": 0,
            "defender_dmg": 0,
            "exp_attacker": 0,
            "exp_defender": 0,
        }

    # Reset per-combat passives
    for u in (attacker, defender):
        u.passive_used["Sol_triggered"] = False

    # ─── Attacker strikes ───
    dmg, alive = _roll_strike(attacker, defender, fc["hit"], fc["dmg"], fc["crit"], chapter, log)
    a_dmg += dmg

    # ─── Counter (if defender alive) ───
    a_alive = True
    if alive and fc["can_counter"] and fc["counter"]:
        c = fc["counter"]
        d2, a_alive = _roll_strike(defender, attacker, c["hit"], c["dmg"], c["crit"], chapter, log)
        d_dmg += d2

    # ─── Double attack (attacker, if both alive) ───
    if alive and a_alive and fc["dbl"]:
        dmg2, alive = _roll_strike(attacker, defender, fc["hit"], fc["dmg"], fc["crit"], chapter, log)
        a_dmg += dmg2

    # ─── Double counter (defender, if both alive) ───
    if alive and a_alive and fc["can_counter"] and fc["counter"] and fc["counter"]["dbl"]:
        c = fc["counter"]
        d3, a_alive = _roll_strike(defender, attacker, c["hit"], c["dmg"], c["crit"], chapter, log)
        d_dmg += d3

    # ─── Weapon durability ───
    if attacker.weapon and attacker.weapon.get("uses") is not None:
        attacker.weapon["uses"] = max(0, attacker.weapon["uses"] - 1)
    if defender.weapon and fc["can_counter"] and defender.weapon.get("uses") is not None:
        defender.weapon["uses"] = max(0, defender.weapon["uses"] - 1)

    # ─── Determine outcomes ───
    a_result = "kill" if not alive else "win" if a_dmg > 0 else "survive"
    d_result = "kill" if not a_alive else ("loss" if not alive else "survive")

    attacker.record_combat(defender, chapter, True, a_dmg, d_dmg, a_result)
    defender.record_combat(attacker, chapter, False, d_dmg, a_dmg, d_result)

    # ─── Experience ───
    level_diff = defender.level - attacker.level
    base_exp = 30 if not alive else 10
    exp_a = max(1, min(100, base_exp + level_diff * 3))
    exp_d = 5 if a_alive else 0

    # ─── Mark defeated ───
    # FIXED — units.py's chapter_fallen field exists and is faithfully
    # saved/loaded by save_state.py, but nothing anywhere ever SET it —
    # this is the actual point of death, and `chapter` was already a
    # parameter threaded all the way through _roll_strike() without ever
    # being used for anything. Without this, permadeath had no real
    # effect: a character who died in Chapter 1 was exactly as available
    # for Chapter 2 as one who survived, since nothing recorded which
    # chapter (if any) they fell in. See unit_factory.py's
    # build_player_units() for the matching fix that actually checks this.
    if not alive:
        defender.is_alive = False
        if defender.chapter_fallen is None:
            defender.chapter_fallen = chapter
        log.append(f"{defender.name} was defeated.")
    if not a_alive:
        attacker.is_alive = False
        if attacker.chapter_fallen is None:
            attacker.chapter_fallen = chapter
        log.append(f"{attacker.name} was defeated.")

    return {
        "log": log,
        "attacker_alive": a_alive,
        "defender_alive": alive,
        "attacker_dmg": a_dmg,
        "defender_dmg": d_dmg,
        "exp_attacker": exp_a,
        "exp_defender": exp_d,
    }


def apply_exp(unit: Unit, amount: int) -> list[str]:
    """Apply experience to a unit and return level-up messages"""
    return unit.gain_exp(amount)
