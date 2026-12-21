"""
Factions: persistent stance and strength, deployment packs, named bosses.

A map's enemy and ally slots are filled from the faction the chapter variant gives them (atlas.Variant.enemy /
.ally / .sides). Each faction pack maps a slot role (mapfile marks m r k c h g B) to an enemy archetype
(campaign.classes.ENEMY).

State moves with decisions (GAME_DESIGN_DECISIONS.md, Factions): crossroads options and battle results change a
faction's strength (0-100) and stance (allied / wavering / hostile).
    strength >= 75: enemies of that faction are one level higher and bring every reinforcement group
    strength <= 25: one level lower, and the last reinforcement group stays home
    stance: a variant's "neutral" side turns ally when the faction is allied and enemy when it is hostile
Battle results: every unit of a faction that dies costs it 2 strength; every one that flees under the
breakpoint costs 1 and moves its regard toward allied by 1 point (3 points = one stance step).
"""
from __future__ import annotations

from dataclasses import dataclass, field

STANCES = ("allied", "wavering", "hostile")


@dataclass(frozen=True)
class Faction:
    key: str
    name: str
    pack: dict                       # role -> enemy archetype
    stance: str = "wavering"
    strength: int = 60
    level_offset: int = 0            # militia and clerks fight below the line army
    note: str = ""


_LINE = dict(m="soldier", r="archer", k="rider", c="mage", h="cleric", g="knight", B="knight")
FACTIONS = {f.key: f for f in [
    Faction("imperium", "the Dark Imperium", _LINE, "hostile", 90,
            note="Emperor Malachar's line army, come over the Spine."),
    Faction("ninth_span", "the Ninth Span", dict(_LINE, m="sapper", g="sapper", k="soldier", B="sapper"),
            "wavering", 60, note="Imperium bridge engineers ordered to drop every bridge behind a retreat."),
    Faction("held_chairs", "the Held Chairs", _LINE, "wavering", 60,
            note="Lords who lost their seats and will back any army that wins them back."),
    Faction("unpaid", "the Unpaid", dict(_LINE, m="fighter", k="soldier", c="archer", g="fighter", B="fighter"),
            "wavering", 55, note="Discharged veterans holding the border hills."),
    Faction("doorward", "the Doorward Knights", dict(_LINE, m="knight", k="soldier", c="cleric", g="warden",
                                                      B="warden"),
            "wavering", 70, note="An order sworn to thresholds; each knight holds one door."),
    Faction("naming_office", "the Naming Office", dict(_LINE, m="soldier", k="soldier", c="cleric", g="soldier",
                                                        B="soldier"),
            "wavering", 40, -2, note="A Free Cities office writing both armies' dead into one register."),
    Faction("crown", "the crown's levies", _LINE, "allied", 40, note="What is left of the king's muster."),
    Faction("free_cities", "the Free Cities", dict(_LINE, m="fighter", k="thief", g="soldier"), "wavering", 60,
            note="Brighthaven's council and its marines."),
    Faction("wreckers", "the Gull Strand wreckers", dict(_LINE, m="brigand", k="thief", c="brigand", g="brigand",
                                                         B="brigand"),
            "hostile", 30, -1),
    Faction("villagers", "local folk", dict(_LINE, m="fighter", k="thief", c="fighter", g="fighter", B="fighter"),
            "allied", 20, -3),
]}


@dataclass(frozen=True)
class Boss:
    key: str
    name: str
    archetype: str
    faction: str
    bonus: int                       # added to every combat stat (x2 to HP)


BOSSES = {b.key: b for b in [
    Boss("ludmila_orlak", "Ludmila Orlak, Warden", "warden", "doorward", 3),
    Boss("emeric_lauzon", "Sir Emeric Lauzon", "rider", "held_chairs", 3),
    Boss("chancellor", "Chancellor Aurelian Tesk", "mage", "imperium", 4),
    Boss("regent", "Regent Basil Kantakouzenos", "knight", "imperium", 5),
    Boss("imperium_general", "General Theodora Melissene", "rider", "imperium", 6),
    Boss("perpetua_voss", "Dame Perpetua Voss", "knight", "held_chairs", 5),
]}


@dataclass
class FactionState:
    stance: dict = field(default_factory=lambda: {k: f.stance for k, f in FACTIONS.items()})
    strength: dict = field(default_factory=lambda: {k: f.strength for k, f in FACTIONS.items()})
    regard: dict = field(default_factory=lambda: {k: 0 for k in FACTIONS})

    def shift(self, key: str, strength: int = 0, stance_steps: int = 0) -> None:
        """stance_steps > 0 moves toward allied, < 0 toward hostile."""
        if key not in FACTIONS:
            return
        self.strength[key] = max(0, min(100, self.strength[key] + strength))
        i = STANCES.index(self.stance[key]) - stance_steps
        self.stance[key] = STANCES[max(0, min(2, i))]

    def battle_result(self, key: str, killed: int, fled: int) -> None:
        self.shift(key, -2 * killed - fled)
        self.regard[key] += fled
        while self.regard[key] >= 3:
            self.regard[key] -= 3
            self.shift(key, 0, 1)

    def level_offset(self, key: str) -> int:
        s = self.strength.get(key, 50)
        return FACTIONS[key].level_offset + (1 if s >= 75 else -1 if s <= 25 else 0)

    def drops_last_wave(self, key: str) -> bool:
        return self.strength.get(key, 50) <= 25

    def role_for(self, key: str, authored: str) -> str:
        """A variant's side role, adjusted by stance for neutral sides."""
        if authored != "neutral":
            return authored
        st = self.stance.get(key, "wavering")
        return {"allied": "ally", "hostile": "enemy"}.get(st, "neutral")

    def to_dict(self) -> dict:
        return dict(stance=dict(self.stance), strength=dict(self.strength), regard=dict(self.regard))

    @classmethod
    def from_dict(cls, d: dict) -> "FactionState":
        fs = cls()
        fs.stance.update(d.get("stance", {}))
        fs.strength.update(d.get("strength", {}))
        fs.regard.update(d.get("regard", {}))
        return fs
