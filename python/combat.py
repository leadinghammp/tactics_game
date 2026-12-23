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
from status_effects import passives_of, PASSIVES
from units import DOUBLE_SPEED_GAP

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
    # Campaign units (campaign.battle) carry their own rank-based lookup.
    fn = getattr(unit, "support_bonus_fn", None)
    if fn is not None:
        out = []
        for ally in supporters:
            out.extend(fn(unit, ally))
        return out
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


_NO_MODS: dict = {}
# The battle being played when someone on the field has a promoted class's skills (campaign.skill_rules), else
# None. Callers that stand for Godot's forecast() pass it to build_forecast() as ctx.
SKILL_BATTLE = None


def _strike_numbers(striker: "Unit", target: "Unit",
                    target_ter_def: int, target_ter_avo: int,
                    weather_effect: dict | None,
                    striker_supporters: "list[Unit] | None",
                    target_supporters: "list[Unit] | None",
                    sm: dict | None = None, tm: dict | None = None) -> dict:
    """Hit/dmg/crit/double for one side striking the other.

    Used for BOTH the attack and the counter, so the two always follow the
    same rules. Before, the counter ignored the attacker's own tile and the
    weather and was never clamped to 100, so rain punished whoever started
    a fight and spared whoever countered.
    """
    sw, tw = striker.weapon, target.weapon
    wt = weapon_triangle_bonus(sw, tw) if tw else 0
    if wt < 0 and getattr(striker, "cskills", None):      # Versatile: no weapon-triangle disadvantage
        from campaign import skill_rules
        if skill_rules.skilled(striker, "versatile"):
            wt = 0
    magic = bool(sw.get("magic", False))
    # sm / tm: what the promoted classes' skills, auras and ailments add to the striker and the target
    # (campaign.skill_rules.mods); empty for everyone else, which leaves these numbers exactly as before
    sm = sm or _NO_MODS
    tm = tm or _NO_MODS
    luck = tm.get("luck", 0)
    avoid = target.avoid() if not luck else max(0, target.stat("speed") * 2 + target.stat("luck") + luck)
    guard_mod = tm.get("res" if magic else "def", 0)
    guard = target.effective_def(not magic) if not guard_mod else \
        max(0, target.stat("resistance" if magic else "defence") + guard_mod)
    crit_rate = striker.crit_rate() if not sm.get("crit") else \
        max(0, striker.stat("skill") // 2 + sw.get("crit", 0) + sm["crit"])
    crit_avoid = target.crit_avoid() if not luck else max(0, target.stat("luck") + luck)
    hit_mod = weather_effect.get("hit_modifier", 0) if weather_effect else 0
    avoid_mod = weather_effect.get("avoid_modifier", 0) if weather_effect else 0
    off = _offense_support_modifiers(striker, striker_supporters, magic)
    dfn = _defense_support_modifiers(target, target_supporters)

    hit = (striker.hit_rate() + wt * 15 + off["hit"] + sm.get("hit", 0)
           - avoid - target_ter_avo - dfn["avoid"] - tm.get("avoid", 0)
           + hit_mod - avoid_mod)
    # Campaign hammers (campaign.gear) count their might three times against armour.
    eff = 2 * sw.get("might", 0) if (sw.get("effective") == "armour" and getattr(target, "armoured", False)) else 0
    dmg = max(0, striker.effective_atk() + wt + off["dmg"] + eff + sm.get("dmg", 0)
              - guard - target_ter_def - dfn["dmg_reduction"] - tm.get("prot", 0))
    crit = (crit_rate + off["crit"]
            - crit_avoid - dfn["crit_reduction"] - tm.get("dodge", 0))
    aspd = sm.get("aspd", 0) - tm.get("aspd", 0)
    return {
        "hit": max(0, min(100, hit)),
        "dmg": dmg,
        "crit": max(0, min(100, crit)),
        "dbl": striker.can_double(target) if not aspd else
        striker.attack_speed() + aspd - target.attack_speed() >= DOUBLE_SPEED_GAP,
    }


def _can_counter(attacker: "Unit", defender: "Unit") -> bool:
    """The defender strikes back if it holds a usable, non-staff weapon
    whose range covers the attacker."""
    dw = defender.weapon
    if not defender.can_use_weapon() or dw.get("type") == "staff":
        return False
    dist = abs(attacker.x - defender.x) + abs(attacker.y - defender.y)
    return dw["range"][0] <= dist <= dw["range"][1]


_NO_FORECAST = {"hit": 0, "dmg": 0, "crit": 0, "dbl": False, "counter": {},
                "can_counter": False, "no_weapon": True}


def build_forecast(attacker: Unit, defender: Unit,
                    def_terrain_def: int = 0,
                    def_terrain_avo: int = 0,
                    weather_effect: dict | None = None,
                    attacker_supporters: "list[Unit] | None" = None,
                    defender_supporters: "list[Unit] | None" = None,
                    atk_terrain_def: int = 0,
                    atk_terrain_avo: int = 0,
                    ctx=None) -> dict:
    """
    Build combat forecast without resolving.

    Returns: {
        "hit": int (0-100), "dmg": int (0+), "crit": int (0-100), "dbl": bool,
        "counter": {"hit", "dmg", "crit", "dbl"} or {},
        "can_counter": bool,
        "no_weapon": bool,   # attacker cannot attack at all (no weapon / silenced caster)
    }

    `def_terrain_*` is the defender's tile, `atk_terrain_*` the attacker's
    tile (used when the defender counters). Supporters are the units the
    caller found within support range of each side; weather is the
    {"hit_modifier", "avoid_modifier"} dict from weather.py. Both
    directions use `_strike_numbers()`, so terrain, weather and supports
    apply to the counter exactly as they do to the attack.
    """
    if not attacker.can_use_weapon():
        return dict(_NO_FORECAST, counter={})

    # ctx: the battle, when the promoted classes' skills are on the field (campaign.skill_rules); the attacker
    # stands where it strikes from
    am = dm = None
    if ctx is not None:
        from campaign import skill_rules as sr
        gap = abs(attacker.x - defender.x) + abs(attacker.y - defender.y)
        am = sr.mods(ctx, attacker, defender, True, (attacker.x, attacker.y), gap)
        dm = sr.mods(ctx, defender, attacker, False, (defender.x, defender.y), gap)
    fc = _strike_numbers(attacker, defender, def_terrain_def, def_terrain_avo,
                         weather_effect, attacker_supporters, defender_supporters, am, dm)
    can_counter = _can_counter(attacker, defender)
    if ctx is not None:
        if sr.brave(attacker):
            fc["times"] = 2
        dw = defender.weapon
        if not can_counter and gap <= 2 and sr.skilled(defender, "counter") and defender.can_use_weapon() \
                and dw.get("type") != "staff":
            can_counter = True
        if can_counter and sr.blocks_counter(ctx, attacker, defender, (attacker.x, attacker.y), gap):
            can_counter = False
    counter = {}
    if can_counter:
        counter = _strike_numbers(defender, attacker, atk_terrain_def, atk_terrain_avo,
                                  weather_effect, defender_supporters, attacker_supporters, dm, am)
    fc.update(counter=counter, can_counter=can_counter, no_weapon=False)
    return fc


# ─── Combat Resolution ───

def _roll_strike(atk: Unit, dfd: Unit,
                 forecast_hit: int, forecast_dmg: int, forecast_crit: int,
                 chapter: int, result_log: list[str],
                 events: "list[dict] | None" = None, actor: str = "atk") -> tuple[int, bool]:
    """
    Resolve a single strike in combat.

    Returns: (damage_dealt, target_still_alive)
    """
    roll = random.randint(1, 100)
    if roll > forecast_hit:
        result_log.append(f"{atk.name} missed!")
        if events is not None:
            events.append({"actor": actor, "hit": False, "dmg": 0, "crit": False,
                           "target_hp": dfd.hp, "attacker_hp": atk.hp, "lethal": False,
                           "passive": None})
        return 0, True

    dmg = forecast_dmg
    crit = False
    passive = None
    if random.randint(1, 100) <= forecast_crit:
        dmg *= 3
        crit = True
        result_log.append("CRITICAL HIT!")

    passives = passives_of(atk)

    # Lethality: instant defeat, never against a boss.
    if "lethality" in passives and not dfd.is_boss and dmg < dfd.hp:
        if random.randint(1, 100) <= PASSIVES["lethality"].chance:
            dmg = dfd.hp
            passive = "lethality"
            result_log.append("Lethality!")

    dealt = min(dmg, dfd.hp)

    # Sol: heal the damage actually dealt, at most once per combat.
    sol_heal = 0
    if "sol" in passives and not atk.passive_used.get("Sol_triggered") and dealt > 0:
        if random.randint(1, 100) <= PASSIVES["sol"].chance:
            sol_heal = min(dealt, atk.max_hp - atk.hp)
            atk.passive_used["Sol_triggered"] = True
            passive = passive or "sol"
            result_log.append(f"Sol: +{sol_heal} HP")

    dfd.hp -= dealt
    atk.hp += sol_heal

    msg = f"{atk.name} → {dfd.name}: {dealt}"
    if crit:
        msg += " (CRIT)"
    result_log.append(msg)

    if events is not None:
        events.append({"actor": actor, "hit": True, "dmg": dealt, "crit": crit,
                       "target_hp": dfd.hp, "attacker_hp": atk.hp, "lethal": dfd.hp <= 0,
                       "passive": passive})
    return dealt, dfd.hp > 0


def combat_exp(unit: Unit, opponent: Unit, killed: bool, dealt_damage: bool) -> int:
    """EXP for one side of an exchange, the same rule for attacker and
    defender: 30 for a kill, 10 for landing damage, 5 for taking part,
    +3 per level the opponent is above you. A unit that died gets 0."""
    if not unit.is_alive:
        return 0
    base = 30 if killed else 10 if dealt_damage else 5
    return max(1, min(100, base + (opponent.level - unit.level) * 3))


def _mark_defeated(unit: Unit, chapter: int, log: list[str]) -> None:
    # chapter_fallen is what permadeath reads (see unit_factory.build_player_units()).
    unit.is_alive = False
    if unit.chapter_fallen is None:
        unit.chapter_fallen = chapter
    log.append(f"{unit.name} was defeated.")


def resolve_combat(attacker: Unit, defender: Unit,
                    def_terrain_def: int = 0,
                    def_terrain_avo: int = 0,
                    chapter: int = 1,
                    weather_effect: dict | None = None,
                    attacker_supporters: "list[Unit] | None" = None,
                    defender_supporters: "list[Unit] | None" = None,
                    atk_terrain_def: int = 0,
                    atk_terrain_avo: int = 0,
                    ctx=None) -> dict:
    """
    Execute full combat exchange with all possible strikes.

    Sequence:
    1. Attacker strikes
    2. If defender survives: counter (if it has a usable weapon in range)
    3. If both alive: attacker double (clear attack-speed lead)
    4. If both alive: defender double counter

    Returns: {
        "log": list[str], "strikes": list[dict],
        "attacker_alive": bool, "defender_alive": bool,
        "attacker_dmg": int, "defender_dmg": int,
        "exp_attacker": int, "exp_defender": int,
    }

    Takes the same terrain/weather/supporter arguments as build_forecast(),
    so the roll uses exactly the numbers the player was shown.
    """
    fc = build_forecast(attacker, defender, def_terrain_def, def_terrain_avo, weather_effect,
                        attacker_supporters, defender_supporters,
                        atk_terrain_def, atk_terrain_avo, ctx)
    log = []
    events: list[dict] = []   # real, ordered strikes -- the combat animator replays these
    a_dmg = d_dmg = 0

    # A 0% hit chance is still an attack; only "cannot attack at all" stops here.
    if fc["no_weapon"]:
        return {
            "log": [f"{attacker.name} cannot attack!"],
            "strikes": [],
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

    c = fc["counter"]
    if ctx is not None:
        # the promoted classes' rules (campaign.skill_rules): brave and Omen change the order, procs the dice
        from campaign import skill_rules as sr
        for s, t, f, actor in sr.strike_order(attacker, defender, fc):
            if attacker.hp > 0 and defender.hp > 0:
                dealt = sr.roll(s, t, f, events, actor)
                if actor == "atk":
                    a_dmg += dealt
                else:
                    d_dmg += dealt
        alive, a_alive = defender.hp > 0, attacker.hp > 0
        return _finish_combat(attacker, defender, chapter, log, events, a_dmg, d_dmg, alive, a_alive)

    # ─── Attacker strikes ───
    dmg, alive = _roll_strike(attacker, defender, fc["hit"], fc["dmg"], fc["crit"], chapter, log, events, "atk")
    a_dmg += dmg

    # ─── Counter (if defender alive) ───
    a_alive = True
    if alive and fc["can_counter"]:
        d2, a_alive = _roll_strike(defender, attacker, c["hit"], c["dmg"], c["crit"], chapter, log, events, "dfd")
        d_dmg += d2

    # ─── Double attack (attacker, if both alive) ───
    if alive and a_alive and fc["dbl"]:
        dmg2, alive = _roll_strike(attacker, defender, fc["hit"], fc["dmg"], fc["crit"], chapter, log, events, "atk")
        a_dmg += dmg2

    # ─── Double counter (defender, if both alive) ───
    if alive and a_alive and fc["can_counter"] and c["dbl"]:
        d3, a_alive = _roll_strike(defender, attacker, c["hit"], c["dmg"], c["crit"], chapter, log, events, "dfd")
        d_dmg += d3
    return _finish_combat(attacker, defender, chapter, log, events, a_dmg, d_dmg, alive, a_alive)


def _finish_combat(attacker, defender, chapter, log, events, a_dmg, d_dmg, alive, a_alive) -> dict:
    # ─── Weapon durability: one use per strike actually made ───
    for unit, actor in ((attacker, "atk"), (defender, "dfd")):
        n = sum(1 for e in events if e["actor"] == actor)
        if n and unit.weapon and unit.weapon.get("uses") is not None:
            unit.weapon["uses"] = max(0, unit.weapon["uses"] - n)

    # ─── Determine outcomes ───
    a_result = "kill" if not alive else "win" if a_dmg > 0 else "survive"
    d_result = "kill" if not a_alive else ("loss" if not alive else "survive")

    attacker.record_combat(defender, chapter, True, a_dmg, d_dmg, a_result)
    defender.record_combat(attacker, chapter, False, d_dmg, a_dmg, d_result)

    # ─── Mark defeated ───
    if not alive:
        _mark_defeated(defender, chapter, log)
    if not a_alive:
        _mark_defeated(attacker, chapter, log)

    # ─── Experience (same rule for both sides; the caller applies it) ───
    exp_a = combat_exp(attacker, defender, not alive, a_dmg > 0)
    exp_d = combat_exp(defender, attacker, not a_alive, d_dmg > 0)

    return {
        "log": log,
        "strikes": events,
        "attacker_alive": a_alive,
        "defender_alive": alive,
        "attacker_dmg": a_dmg,
        "defender_dmg": d_dmg,
        "exp_attacker": exp_a,
        "exp_defender": exp_d,
    }


def apply_exp(unit: Unit, amount: int) -> list[str]:
    """Apply experience to a unit and return level-up messages"""
    if amount <= 0 or not unit.is_alive:
        return []
    if getattr(unit, "cskills", None):                    # Scholar and the like (campaign.skill_rules)
        from campaign import skill_rules
        amount = skill_rules.exp_after_skills(unit, amount)
    return unit.gain_exp(amount)
