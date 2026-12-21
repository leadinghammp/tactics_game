"""
status_effects.py - What statuses and passives actually do in battle.

Before this module, `Unit.status` was a bare string that skills set and
nothing read: burn never burned, slow never slowed. Passives were two
hard-coded class-name checks inside combat.py (one of which, Sol, nothing
could ever switch on).

Statuses
--------
Each status has a duration (`Unit.status_turns`) and any of:
  * stat modifiers, read by Unit's combat-stat methods (so forecasts,
    doubling and the enemy AI all see them automatically);
  * a movement penalty, read by movement.unit_movement();
  * damage at the start of the afflicted unit's phase. Status damage never
    kills: it stops at 1 HP, so a death always comes from an action
    someone took;
  * `blocks_magic`: the unit cannot cast tomes, swing staves or use skills.

Passives
--------
A unit's passives come from two places: its class (CLASS_PASSIVES) and any
passive id in its learned `skill_ids`. So `unit.learn_skill("sol")` is all it
takes to give a unit Sol.
"""
from __future__ import annotations
from dataclasses import dataclass, field


@dataclass(frozen=True)
class StatusDef:
    name: str
    description: str
    stat_mods: dict = field(default_factory=dict)   # Unit attribute -> delta
    move_penalty: int = 0
    dot_fraction: float = 0.0                        # share of max HP lost per phase
    blocks_magic: bool = False


STATUSES: dict[str, StatusDef] = {
    "burn": StatusDef("Burn", "Loses 1/10 max HP each turn.", dot_fraction=0.10),
    "poisoned": StatusDef("Poison", "Loses 1/10 max HP each turn.", dot_fraction=0.10),
    "slow": StatusDef("Slow", "-4 Speed, -2 Move.", stat_mods={"speed": -4}, move_penalty=2),
    "curse": StatusDef("Curse", "-3 Defence and Resistance, -10 Luck.",
                       stat_mods={"defence": -3, "resistance": -3, "luck": -10}),
    "broken": StatusDef("Broken", "-5 Defence.", stat_mods={"defence": -5}),
    "silenced": StatusDef("Silence", "Cannot use tomes, staves or skills.", blocks_magic=True),
}

# Used when something applies a status without saying how long it lasts.
DEFAULT_DURATION = 2


def get_status(unit) -> StatusDef | None:
    return STATUSES.get(getattr(unit, "status", None) or "")


def stat_mod(unit, stat: str) -> int:
    """Total modifier the unit's current status applies to `stat`."""
    st = get_status(unit)
    return st.stat_mods.get(stat, 0) if st else 0


def move_penalty(unit) -> int:
    st = get_status(unit)
    return st.move_penalty if st else 0


def blocks_magic(unit) -> bool:
    st = get_status(unit)
    return bool(st and st.blocks_magic)


def apply_status(unit, status: str, turns: int = 0) -> None:
    """Afflict `unit`. A new status replaces the old one (one at a time)."""
    unit.status = status
    unit.status_turns = turns if turns > 0 else DEFAULT_DURATION


def clear_status(unit) -> None:
    unit.status = None
    unit.status_turns = 0


def tick_phase_start(units: list) -> list[dict]:
    """Run start-of-phase status effects for `units` (the side about to act).

    Returns one event per affected unit: {"unit", "dmg", "expired": bool}
    so the caller can show popups. Damage is applied, then the remaining
    duration drops by one; the status clears when it reaches 0.
    """
    events = []
    for u in units:
        if not u.is_alive or not u.status:
            continue
        st = get_status(u)
        dmg = 0
        if st and st.dot_fraction > 0:
            dmg = min(max(1, int(u.max_hp * st.dot_fraction)), max(0, u.hp - 1))
            u.hp -= dmg
        u.status_turns = getattr(u, "status_turns", 0) - 1
        expired = u.status_turns <= 0
        if expired:
            clear_status(u)
        events.append({"unit": u, "dmg": dmg, "expired": expired})
    return events


# ─── Passives ───

@dataclass(frozen=True)
class PassiveDef:
    name: str
    description: str
    chance: int            # percent, rolled on each landed strike


PASSIVES: dict[str, PassiveDef] = {
    "lethality": PassiveDef("Lethality", "10% on hit: defeat a non-boss outright.", 10),
    "sol": PassiveDef("Sol", "30% on hit, once per combat: heal HP equal to the damage dealt.", 30),
}

# Lower-case class name (as in class_tree.py) -> passive ids it grants.
CLASS_PASSIVES: dict[str, tuple[str, ...]] = {
    "assassin": ("lethality",),
}


def passives_of(unit) -> set[str]:
    out = set(CLASS_PASSIVES.get(str(getattr(unit, "unit_class", "")).lower(), ()))
    out.update(s for s in getattr(unit, "skill_ids", []) if s in PASSIVES)
    return out
