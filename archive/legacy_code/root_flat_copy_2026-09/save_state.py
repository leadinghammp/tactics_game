"""
Save state: persists roster, chapter progress, family tree, combat history, 
terrain state, and game progression with version migration support.
"""
import json
import os
from pathlib import Path
from dataclasses import asdict
from typing import Optional
from units import Unit, Background, FamilyNode, CombatRecord, SupportTier


SAVE_DIR = Path("saves")
SAVE_VERSION = 2  # Increment when save format changes


def _unit_to_dict(u: Unit) -> dict:
    """Serialize unit to dictionary"""
    return {
        "uid": u.uid,
        "name": u.name,
        "unit_class": u.unit_class,
        "promoted_class": u.promoted_class,
        "promotion_level": u.promotion_level,
        "team": u.team,
        "x": u.x,
        "y": u.y,
        "level": u.level,
        "hp": u.hp,
        "max_hp": u.max_hp,
        "strength": u.strength,
        "magic": u.magic,
        "skill": u.skill,
        "speed": u.speed,
        "luck": u.luck,
        "defence": u.defence,
        "resistance": u.resistance,
        "exp": u.exp,
        "is_alive": u.is_alive,
        "moved": u.moved,
        "attacked": u.attacked,
        "status": u.status,
        "weapon_ranks": u.weapon_ranks,
        "inventory": u.inventory,
        "equipped": u.equipped,
        "supply": {"amount": u.supply.amount, "max": u.supply.max},
        
        # Skills
        "skill_ids": u.skill_ids,
        "equipped_skill_id": u.equipped_skill_id,
        "learned_skills": [
            {
                "skill_id": ls.skill_id,
                "level_learned": ls.level_learned,
                "cooldown": ls.cooldown,
                "max_cooldown": ls.max_cooldown,
            }
            for ls in u.learned_skills
        ],
        
        # Relationships
        "support_points": {str(k): v for k, v in u.support_points.items()},
        "support_tiers": {
            str(k): {
                "uid_other": v.uid_other,
                "tier": v.tier,
                "seen": v.seen,
                "dialogue_pool": v.dialogue_pool,
            }
            for k, v in u.support_tiers.items()
        },
        
        # Combat history
        "combat_history": [
            {
                "opponent_uid": r.opponent_uid,
                "opponent_name": r.opponent_name,
                "chapter": r.chapter,
                "attacker": r.attacker,
                "damage_dealt": r.damage_dealt,
                "damage_taken": r.damage_taken,
                "result": r.result,
            }
            for r in u.combat_history
        ],
        
        # Family
        "family": {
            "uid": u.family.uid,
            "parent_uids": u.family.parent_uids,
            "child_uids": u.family.child_uids,
            "spouse_uid": u.family.spouse_uid,
            "siblings": u.family.siblings,
        },
        
        # Background
        "background": {
            "origin": u.background.origin,
            "motivation": u.background.motivation,
            "secret": u.background.secret,
            "full_bio": u.background.full_bio,
        } if u.background else None,
        
        "chapter_fallen": u.chapter_fallen,
    }


def _unit_from_dict(d: dict) -> Unit:
    """Deserialize unit from dictionary"""
    from units import Supply, LearnedSkill
    
    u = Unit(
        uid=d["uid"],
        name=d["name"],
        unit_class=d["unit_class"],
        team=d["team"],
        x=d["x"],
        y=d["y"],
        level=d["level"],
        hp=d["hp"],
        max_hp=d["max_hp"],
        strength=d["strength"],
        magic=d["magic"],
        skill=d["skill"],
        speed=d["speed"],
        luck=d["luck"],
        defence=d["defence"],
        resistance=d["resistance"],
        exp=d.get("exp", 0),
        is_alive=d.get("is_alive", True),
        moved=d.get("moved", False),
        attacked=d.get("attacked", False),
        weapon_ranks=d.get("weapon_ranks", {}),
        inventory=d.get("inventory", []),
        equipped=d.get("equipped", 0),
        status=d.get("status"),
    )
    
    # Skills
    u.skill_ids = d.get("skill_ids", [])
    u.equipped_skill_id = d.get("equipped_skill_id")
    u.promotion_level = d.get("promotion_level", 0)
    u.promoted_class = d.get("promoted_class")
    
    u.learned_skills = [
        LearnedSkill(
            skill_id=ls["skill_id"],
            level_learned=ls["level_learned"],
            cooldown=ls.get("cooldown", 0),
            max_cooldown=ls.get("max_cooldown", 3),
        )
        for ls in d.get("learned_skills", [])
    ]
    
    # Supply
    supply_data = d.get("supply", {})
    u.supply = Supply(
        amount=supply_data.get("amount", 100),
        max=supply_data.get("max", 100),
    )
    
    # Support
    u.support_points = {int(k): v for k, v in d.get("support_points", {}).items()}
    u.support_tiers = {
        int(k): SupportTier(
            uid_other=v["uid_other"],
            tier=v["tier"],
            seen=v.get("seen", False),
            dialogue_pool=v.get("dialogue_pool", []),
        )
        for k, v in d.get("support_tiers", {}).items()
    }
    
    # Combat history
    u.combat_history = [
        CombatRecord(**r) for r in d.get("combat_history", [])
    ]
    
    # Family
    f = d.get("family", {})
    u.family = FamilyNode(
        uid=u.uid,
        parent_uids=f.get("parent_uids", []),
        child_uids=f.get("child_uids", []),
        spouse_uid=f.get("spouse_uid"),
        siblings=f.get("siblings", []),
    )
    
    # Background
    if d.get("background"):
        b = d["background"]
        u.background = Background(
            origin=b["origin"],
            motivation=b["motivation"],
            secret=b["secret"],
            full_bio=b["full_bio"],
        )
    
    u.chapter_fallen = d.get("chapter_fallen")
    
    return u


class SaveState:
    """Game state that can be persisted to disk"""
    
    def __init__(self):
        self.slot: int = 0
        self.version: int = SAVE_VERSION
        self.chapter: int = 1
        self.turn: int = 1
        self.gold: int = 0
        self.roster: list[Unit] = []
        self.play_time: int = 0     # seconds
        self.completed_cutscenes: set[str] = set()
        self.completed_tutorials: set[str] = set()
        self.terrain_state: dict = {}  # For fire/water/earth systems
        self.weather_state: dict = {}
        self.supply_state: dict = {}
        self.diplomacy_state: dict = {}

    def save(self, slot: int = 0) -> bool:
        """
        Save game state to disk.
        
        Args:
            slot: Save slot (0-2)
        
        Returns:
            True if successful, False otherwise
        """
        try:
            SAVE_DIR.mkdir(exist_ok=True)
            path = SAVE_DIR / f"save_{slot}.json"
            
            data = {
                "slot": slot,
                "version": self.version,
                "chapter": self.chapter,
                "turn": self.turn,
                "gold": self.gold,
                "play_time": self.play_time,
                "completed_cutscenes": list(self.completed_cutscenes),
                "completed_tutorials": list(self.completed_tutorials),
                "roster": [_unit_to_dict(u) for u in self.roster],
                "terrain_state": self.terrain_state,
                "weather_state": self.weather_state,
                "supply_state": self.supply_state,
                "diplomacy_state": self.diplomacy_state,
            }
            
            path.write_text(json.dumps(data, indent=2))
            print(f"[Save] Slot {slot}: Chapter {self.chapter}, Turn {self.turn}")
            return True
        
        except Exception as e:
            print(f"[Save] ERROR: {e}")
            return False

    @classmethod
    def load(cls, slot: int = 0) -> Optional["SaveState"]:
        """
        Load game state from disk.
        
        Args:
            slot: Save slot (0-2)
        
        Returns:
            SaveState if found and valid, None otherwise
        """
        try:
            path = SAVE_DIR / f"save_{slot}.json"
            if not path.exists():
                return None
            
            data = json.loads(path.read_text())
            
            # Check version and migrate if needed
            version = data.get("version", 1)
            if version < SAVE_VERSION:
                data = _migrate_save(data, version, SAVE_VERSION)
            
            s = cls()
            s.slot = slot
            s.version = version
            s.chapter = data["chapter"]
            s.turn = data["turn"]
            s.gold = data.get("gold", 0)  # .get(): old saves predate this field
            s.play_time = data.get("play_time", 0)
            s.completed_cutscenes = set(data.get("completed_cutscenes", []))
            s.completed_tutorials = set(data.get("completed_tutorials", []))
            s.terrain_state = data.get("terrain_state", {})
            s.weather_state = data.get("weather_state", {})
            s.supply_state = data.get("supply_state", {})
            s.diplomacy_state = data.get("diplomacy_state", {})
            s.roster = [_unit_from_dict(u) for u in data["roster"]]
            
            print(f"[Load] Slot {slot}: Chapter {s.chapter}, Turn {s.turn}")
            return s
        
        except Exception as e:
            print(f"[Load] ERROR: {e}")
            return None

    @classmethod
    def list_saves(cls) -> list[dict]:
        """
        List all available save files.
        
        Returns:
            List of save metadata (slot, chapter, turn, exists)
        """
        SAVE_DIR.mkdir(exist_ok=True)
        saves = []
        
        for slot in range(3):
            path = SAVE_DIR / f"save_{slot}.json"
            if path.exists():
                try:
                    data = json.loads(path.read_text())
                    saves.append({
                        "slot": slot,
                        "chapter": data.get("chapter"),
                        "turn": data.get("turn"),
                        "play_time": data.get("play_time", 0),
                        "exists": True,
                    })
                except:
                    saves.append({"slot": slot, "exists": False})
            else:
                saves.append({"slot": slot, "exists": False})
        
        return saves

    def chapter_complete(self, next_chapter: int) -> None:
        """
        Mark chapter as complete and advance to next chapter.
        - Resets unit positions
        - Clears turn state (moved/attacked)
        - Optionally revives fallen units (permadeath disabled by default)
        """
        self.chapter = next_chapter
        self.turn = 1
        
        for u in self.roster:
            u.moved = False
            u.attacked = False
            u.status = None
            u.passive_used = {}
            
            # Optional: permadeath (toggle via settings)
            if not u.is_alive:
                u.is_alive = True
                u.hp = u.max_hp // 2


def _migrate_save(data: dict, from_version: int, to_version: int) -> dict:
    """
    Migrate save data between versions.
    Add migration logic here as save format evolves.
    """
    if from_version == 1 and to_version == 2:
        # v1 -> v2: Added skill system fields
        for unit in data.get("roster", []):
            if "skill_ids" not in unit:
                unit["skill_ids"] = []
            if "equipped_skill_id" not in unit:
                unit["equipped_skill_id"] = None
            if "learned_skills" not in unit:
                unit["learned_skills"] = []
            if "promotion_level" not in unit:
                unit["promotion_level"] = 0
            if "promoted_class" not in unit:
                unit["promoted_class"] = None
        
        data["version"] = 2
    
    return data
