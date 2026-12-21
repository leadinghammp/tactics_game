"""
tactics_mode.py — Main game loop, state machine, and system integration.
"""
from __future__ import annotations
import pygame
import pygame.freetype
from typing import Optional

from ui_constants import Phase, _tile, GameConfig, DEFAULT_KEYS, C
from ui_panel import SpriteCache
import map_units
from ui_combat_animator import CombatAnimator
from ui_logger import _ilog
from ui_sfx import SFX, ChiptuneEngine
from ui_font import PixelFont
import ui_screens
import epilogue
import ui_skin

# FIXED: these three were still using the dead `core.*` package that has
# never existed in this flat file layout — same root cause as the Item #7b
# / Gap #10 import fixes elsewhere in the codebase (see GAME_DESIGN_DECISIONS.md
# "Module Architecture"). Renamed to match the established core.X ->
# X_updated/X_audited convention. This is the file that actually drives the
# main game loop, so these were previously a guaranteed ModuleNotFoundError
# on startup, not just a TYPE_CHECKING-only import like some of the other
# fixed instances.
from map_engine import ChapterMap, build_chapter
from units import Unit
from combat import build_forecast, resolve_combat, apply_exp
from save_state import SaveState
from difficulty import GameDifficulty, get_settings
import base_camp
import weather as weather_system
import skill_combat
import status_effects
import shop

# Order shown on the difficulty-select screen (see Phase.SETTINGS handling
# below). Index 1 (NORMAL) is the default cursor position.
_DIFFICULTY_CHOICES = [GameDifficulty.EASY, GameDifficulty.NORMAL, GameDifficulty.HARD, GameDifficulty.LUNATIC]
_DIFFICULTY_BLURBS = {
    GameDifficulty.EASY: "Weaker foes. A good way to enjoy the story. Fallen allies return at half health.",
    GameDifficulty.NORMAL: "Foes at full strength. Fallen allies return at half health. Recommended.",
    GameDifficulty.HARD: "Stronger foes, two levels higher. Fallen allies still return at half health.",
    GameDifficulty.LUNATIC: "Far stronger foes, three levels higher. Those who fall stay dead.",
}
from level_scaling import get_scaled_enemy, get_scaled_boss
from maps import get_chapter_enemies, MAPS as _CHAPTER_MAPS
from campaign.play import CampaignFlow

# Number of playable chapters, derived from maps.py (the source of truth for
# chapter data) rather than hardcoded in the base camp flow (bug #11).
CHAPTER_COUNT = len(_CHAPTER_MAPS)
from unit_factory import build_player_units, get_starting_weapon
import items
import enemy_ai

from character_portrait import PortraitType, PortraitEmotion, get_portrait_manager
from character_portrait_registry import register_all_portraits
from character_profile_panel import CharacterProfilePanel, CharacterDetailsPanelSmall
from cutscene_system import CutscenePlayer, get_cutscene, without


# Terrain colors
TERRAIN_COLORS = {
    "grass": (100, 180, 60),
    "forest": (60, 120, 40),
    "water": (60, 120, 200),
    "mountain": (140, 140, 140),
    "fort": (180, 100, 100),
    "wall": (100, 100, 100),
}

# Cursor movement deltas
CURSOR_MOVES = {
    "up": (0, -1),
    "down": (0, 1),
    "left": (-1, 0),
    "right": (1, 0),
}


class TacticsGame:
    """Main game engine with full system integration."""
    
    def __init__(self, screen_w: int = 1440, screen_h: int = 900):
        """Initialize game engine"""
        global SFX  # FIXED — must be declared before SFX is referenced
        # anywhere in this method (it was used ~20 lines below its
        # reassignment before, which is a real SyntaxError).
        pygame.init()
        # FIXED — every text-rendering call site across ui_panel.py,
        # ui_combat_animator.py, and ui_constants.py consistently uses
        # pygame.freetype.Font's API (.get_rect(), .render_to(), the
        # `size=` render kwarg) — none of that exists on standard
        # pygame.font.Font, which is what was constructed here. In real
        # pygame this crashes with a real AttributeError the instant any
        # panel or combat animation tries to render text — every type
        # hint throughout those files already said pygame.font.Font (now
        # corrected), but every actual call site needs freetype, so the
        # font *construction* here was the one thing out of step, not
        # the many call sites. pygame.freetype needs its own init() call,
        # separate from pygame.init().
        pygame.freetype.init()
        
        self.screen = pygame.display.set_mode((screen_w, screen_h))
        pygame.display.set_caption("Tactics: Fire & Wind")
        self.clock = pygame.time.Clock()
        self.running = True
        
        # Fonts: the game's own pixel lettering (ui_font.py), drop-ins for freetype
        self.fsm = PixelFont(14)
        self.fmd = PixelFont(18)
        self.flg = PixelFont(24)
        
        # Assets
        from assets import AssetRegistry
        self.assets = AssetRegistry()
        self.sprite_cache = SpriteCache(self.assets)
        
        # Portrait & Cutscene systems
        self.portrait_manager = get_portrait_manager(self.assets)
        register_all_portraits(self.portrait_manager)
        self.cutscene_player = CutscenePlayer(self.portrait_manager, SFX, None)
        self._cutscenes_seen: set[str] = set()
        
        # Game state
        self.phase = Phase.TITLE
        self.chapter = 1
        self.turn = 1
        self.map: Optional[ChapterMap] = None
        self.player_units: list[Unit] = []
        self.enemy_units: list[Unit] = []
        self.enemy_ais: dict[int, enemy_ai.EnemyAI] = {}  # uid -> EnemyAI, persists across turns (see enemy_ai.run_enemy_phase's docstring)
        # FIXED — this did not exist before: build_player_units() rebuilt
        # a brand-new Unit from CharacterRoster's static template every
        # single start_chapter() call, silently resetting level/exp/
        # equipment every chapter and making permadeath (chapter_fallen)
        # unenforceable, since no Unit ever survived between chapters to
        # check it on. This persists for the whole campaign (NOT reset in
        # start_chapter(), unlike self.player_units itself).
        self.campaign_roster: dict[int, Unit] = {}
        # The belief-driven campaign (campaign/), when one is running; None for the old five chapters.
        self.flow: Optional[CampaignFlow] = None
        # FIXED — no difficulty setting existed anywhere in this class, which
        # was part of why difficulty scaling had no callers: there was
        # nothing to call it WITH. Defaults to Normal; a menu/settings
        # screen can set this before start_chapter() is called.
        self.difficulty: GameDifficulty = GameDifficulty.NORMAL
        self.current_weather = weather_system.get_chapter_weather(1)
        self.gold: int = 500  # FIXED — no currency concept existed anywhere before this session; see shop.py's module docstring
        self._difficulty_cursor: int = 1  # index into _DIFFICULTY_CHOICES
        self._pending_forecast: Optional[dict] = None
        self._pending_target: Optional[Unit] = None
        self._pending_terrain: tuple = (0, 0)
        self._pending_supporters: tuple = ([], [])
        self._pending_matchup_label: str = ""

        # Base Camp (between-mission hub — see base_camp.py). Entered from
        # Phase.VICTORY instead of jumping straight to the next chapter.
        self._camp_mode: str = "roster"       # "roster" | "unit" | "dialogue"
        self._camp_roster_cursor: int = 0
        self._camp_unit: Optional[Unit] = None
        self._camp_tab: int = 0               # 0=Promote 1=Equip 2=Bonds
        self._camp_option_cursor: int = 0
        self._camp_dialogue_lines: list = []
        self._camp_dialogue_index: int = 0
        self._camp_dialogue_header: str = ""
        self._camp_message: str = ""
        self._epilogue: list = []  # (heading, text) shown after the final chapter
        self._epilogue_page: int = 0
        self._levelup_messages: list[str] = []
        self._inv_cursor: int = 0
        self._inv_message: str = ""
        self._status_message: str = ""
        
        # Walking animation, confirmation window and enemy-phase sequencing
        self._move_anim: Optional[dict] = None
        self._visual_pos: dict[int, tuple[float, float]] = {}   # uid -> animated tile position
        self._walk_tick: int = 0
        self._confirm: Optional[dict] = None
        self._enemy_queue: list[Unit] = []
        self._enemy_active: bool = False
        self._enemy_delay: int = 0
        self._show_enemy_range: bool = False      # hotkey E: show every enemy's threat range
        self._popups: list[dict] = []             # floating +HP / damage text over tiles
        self._range_cache: dict = {}

        self.cursor_pos = (0, 0)
        self.selected_unit: Optional[Unit] = None
        self.movement_tiles: set[tuple] = set()
        self.attack_tiles: set[tuple] = set()
        
        # UI Panels
        self.profile_panel = CharacterProfilePanel(
            pygame.Rect(200, 50, 1000, 800), self.fsm, self.fmd, self.flg,
            self.portrait_manager
        )
        self.details_panel = CharacterDetailsPanelSmall(
            pygame.Rect(10, 10, 250, 160), self.fsm, self.fmd, self.flg,
            self.portrait_manager
        )
        
        # Systems
        self.combat_animator: Optional[CombatAnimator] = None
        self.save_state = SaveState()
        self.config = GameConfig()
        
        SFX = ChiptuneEngine()  # global declared at top of __init__
        
        print("[Game] Initialized")

    def _quicksave(self) -> str:
        """FIXED — self.save_state = SaveState() was created in __init__
        but .save()/.load() were never called from anywhere: the same
        "built, never connected" pattern as everything else in this
        session's audit (see MAINTENANCE_LOG.md). SaveState's schema has
        no difficulty field and no per-battle grid state (positions,
        current enemy_units) -- it's designed for between-mission saves,
        which is exactly where Base Camp calls this from. Always slot 0
        (quicksave) rather than building a full 3-slot picker UI.
        """
        self.save_state.chapter = self.chapter
        self.save_state.turn = self.turn
        self.save_state.gold = self.gold
        self.save_state.roster = list(self.campaign_roster.values())
        self.save_state.completed_cutscenes = set(self._cutscenes_seen)
        self.save_state.weather_state = {"chapter": self.chapter, "type": self.current_weather.weather_type.value}
        ok = self.save_state.save(0)
        return "Game saved." if ok else "Save failed. See the console for details."

    def _quickload(self) -> str:
        """Restore campaign-level state from slot 0. Difficulty isn't part
        of SaveState's schema, so it resets to Normal on load -- same
        documented limitation as the cutscene-seen tracking added earlier
        this session; flagged rather than silently wrong."""
        loaded = SaveState.load(0)
        if loaded is None:
            return "No save found."
        self.chapter = loaded.chapter
        self.turn = loaded.turn
        self.gold = loaded.gold
        self.campaign_roster = {u.uid: u for u in loaded.roster}
        self._cutscenes_seen = set(loaded.completed_cutscenes)
        self.start_chapter(self.chapter)
        return f"Loaded chapter {self.chapter}."

    def start_chapter(self, chapter_id: int) -> None:
        """Load and start a chapter"""
        self.chapter = chapter_id
        self.map = build_chapter(chapter_id)
        if not self.map:
            print(f"[Game] ERROR: Chapter {chapter_id} not found!")
            return
        
        # FIXED — combat.py's build_forecast()/resolve_combat() have
        # accepted a weather_effect dict since early in this project, and
        # save_state.py has a weather_state persistence slot, but nothing
        # ever defined real weather conditions or picked one for a
        # chapter; every battle silently ran with weather_effect=None.
        # See weather.py's module docstring.
        self.current_weather = weather_system.get_chapter_weather(chapter_id)

        self.player_units = []
        self.enemy_units = []
        self.enemy_ais = {}
        # FIXED — enemy_units was declared and reset here but never
        # actually populated anywhere in the game loop; nothing spawned an
        # enemy or a boss into a battle, which is also why difficulty/level
        # scaling had no callers (there was no spawn step to call them
        # from). Built that step here, using maps.py's per-chapter enemy
        # placements + level_scaling.py's difficulty-aware scaling.
        for enemy_spec in get_chapter_enemies(chapter_id):
            scaled = get_scaled_enemy(enemy_spec, self.difficulty)
            x, y = enemy_spec.position
            uid = 1000 + len(self.enemy_units)
            self.enemy_units.append(Unit(
                uid=uid,
                name=f"{scaled['unit_class'].capitalize()} {len(self.enemy_units) + 1}",
                unit_class=scaled["unit_class"], team="enemy", x=x, y=y,
                level=scaled["level"], hp=scaled["hp"], max_hp=scaled["max_hp"],
                strength=scaled["strength"], magic=scaled["magic"],
                skill=scaled["skill"], speed=scaled["speed"],
                luck=scaled["luck"], defence=scaled["defence"],
                resistance=scaled["resistance"],
                # FIXED — enemies spawned with an empty inventory (and
                # therefore Unit.weapon == None) until this point, meaning
                # even a fully-wired AI could never make them actually
                # attack: combat.py treats an unarmed attacker as dealing
                # zero damage. get_starting_weapon() picks a real Weapon
                # item matching the enemy's class archetype.
                inventory=[items.weapon_to_combat_dict(get_starting_weapon(scaled["unit_class"]))],
                equipped=0,
            ))
            self.enemy_ais[uid] = enemy_ai.create_ai(uid, enemy_spec.ai_behavior)

        scaled_boss = get_scaled_boss(chapter_id, self.difficulty)
        if scaled_boss:
            boss_uid = 1000 + len(self.enemy_units)
            self.enemy_units.append(Unit(
                uid=boss_uid, name=scaled_boss["name"],
                unit_class=scaled_boss["unit_class"], team="enemy",
                x=self.map.width - 2, y=self.map.height - 2,
                level=scaled_boss["level"], hp=scaled_boss["hp"],
                max_hp=scaled_boss["max_hp"], strength=scaled_boss["strength"],
                magic=scaled_boss["magic"], skill=scaled_boss["skill"],
                speed=scaled_boss["speed"], luck=scaled_boss["luck"],
                defence=scaled_boss["defence"], resistance=scaled_boss["resistance"],
                # FIXED — same unarmed-boss issue as regular enemies above.
                inventory=[items.weapon_to_combat_dict(get_starting_weapon(scaled_boss["unit_class"]))],
                equipped=0,
                is_boss=True,
            ))
            # Bosses always fight to the finish -- "aggressive" matches
            # every BossDefinition's role better than the generic
            # "standard" regular enemies get.
            self.enemy_ais[boss_uid] = enemy_ai.create_ai(boss_uid, "aggressive")

        # FIXED — self.player_units was declared and reset above but never
        # populated anywhere in the game loop, for the opposite reason
        # enemy_units was empty: player units come from roster selection,
        # and no roster-selection screen exists anywhere in this codebase.
        # unit_factory.py doesn't build that screen (a real UI feature,
        # not attempted here) — it builds the layer underneath where one
        # would plug in: given a chapter, decide a deployable squad from
        # character_roster.py's recruited characters (currently "lowest
        # character_id first, capped at 8" — a placeholder heuristic, see
        # unit_factory.DEFAULT_SQUAD_SIZE's docstring) and spawn them on
        # real terrain near the chapter's player_spawn point, avoiding the
        # enemy positions already placed above.
        occupied = {(u.x, u.y) for u in self.enemy_units}
        # FIXED — permadeath_mode wasn't passed at all originally (an
        # earlier pass at this fix hard-coded always-on permadeath,
        # missing that difficulty.py already has a real permadeath_mode
        # setting — True only for Lunatic). Explicit here rather than
        # relying on build_player_units()'s default, since this is the
        # one real call site that should always reflect current difficulty.
        permadeath = get_settings(self.difficulty).permadeath_mode
        self.player_units = build_player_units(chapter_id, self.map, occupied=occupied,
                                                campaign_roster=self.campaign_roster,
                                                permadeath_mode=permadeath)

        self.portrait_manager.clear_all()
        self._move_anim = None
        self._visual_pos = {}
        self._confirm = None
        self._enemy_queue = []
        self._enemy_active = False
        self._enemy_delay = 0
        self.turn = 1
        self.cursor_pos = (0, 0)
        self.selected_unit = None

        # FIXED — CutscenePlayer was fully wired for input/update/draw
        # (advance/skip/update/done all worked once Phase.CUTSCENE was
        # active), but nothing anywhere ever called load_cutscene() or set
        # that phase in the first place, so cutscene_system.CUTSCENES'
        # actual content (currently "chapter_1_intro") could never play.
        # `once_per_playthrough` (Cutscene's own field) has nothing to
        # check it against anywhere in the codebase, so this tracks it the
        # simplest possible way -- in memory, per TacticsGame instance,
        # not persisted across saves. Good enough for the one cutscene
        # that currently exists; revisit if/when more are added and a
        # real playthrough could plausibly reload chapter 1.
        cutscene = get_cutscene(f"chapter_{chapter_id}_intro")
        if cutscene and not (cutscene.once_per_playthrough and cutscene.id in self._cutscenes_seen):
            self._cutscenes_seen.add(cutscene.id)
            # Nobody who has died for good gets a speaking part.
            fallen = {uid for uid, u in self.campaign_roster.items() if u.chapter_fallen is not None}
            self.cutscene_player.load_cutscene(without(cutscene, fallen))
            self.phase = Phase.CUTSCENE
        else:
            self.phase = Phase.IDLE

        print(f"[Game] Started chapter {chapter_id} "
              f"({len(self.player_units)} player units, {len(self.enemy_units)} enemies, "
              f"difficulty={self.difficulty.value})")

    def _units(self) -> list:
        """Every unit on the field: player, enemy, and in a campaign battle the allies, NPCs and neutrals.
        Units that left by an exit are gone from the field."""
        units = self.player_units + self.enemy_units + (self.flow.others() if self.flow and self.flow.battle else [])
        return [u for u in units if not getattr(u, "escaped", False)]

    def _targets(self) -> list:
        return self.flow.targets() if (self.flow and self.flow.battle) else self.enemy_units

    def _view(self) -> tuple:
        """(tile size, map origin x, y). Campaign maps use whole-number scales of their 32 px art and a camera."""
        if self.flow and self.flow.battle:
            tile, ox, oy, _ = self.flow.view(self.screen, self.map.width, self.map.height)
            return tile, ox, oy
        from ui_constants import _map_origin
        return (_tile(self.screen, self.map.width, self.map.height),
                *_map_origin(self.screen, self.map.width, self.map.height))

    def _find_unit_at(self, x: int, y: int, units: list[Unit]) -> Optional[Unit]:
        """Find unit at position"""
        return next((u for u in units if u.x == x and u.y == y), None)

    def _adjacent_supporters(self, unit: Unit, allies: list[Unit]) -> list[Unit]:
        """Allies of `unit` standing in one of the 4 orthogonally-adjacent
        tiles, i.e. within support-conversation range for this engagement.

        Support conversations (support_conversations.py) and the combat
        bonuses they grant (combat.py's attacker_supporters/
        defender_supporters params) have existed since the class-tree/
        family-tree pass, and are covered by tests, but nothing in the
        actual battle loop ever computed *which* units are close enough to
        support each other -- so the bonus was defined and tested but never
        actually triggered by playing the game. This closes that gap.
        """
        return [
            a for a in allies
            if a is not unit and a.is_alive
            and abs(a.x - unit.x) + abs(a.y - unit.y) == 1
        ]

    def _use_skill_at_cursor(self) -> None:
        """Use the selected unit's equipped active skill on whatever unit
        is at the cursor. See handle_input()'s "skills" key comment for
        why this didn't exist before."""
        target = self._find_unit_at(*self.cursor_pos, self.player_units + self.enemy_units)
        if not target or target is self.selected_unit:
            self._status_message = "No target there."
            return
        skill, reason = skill_combat.can_use_skill(self.selected_unit)
        if skill is None:
            self._status_message = reason
            return
        result = skill_combat.use_skill(self.selected_unit, target, skill, chapter=self.chapter)
        self._status_message = result["log"][-1] if result["log"] else ""
        self.selected_unit.attacked = True
        # Skills earn EXP like attacks and heals do (they used to earn none).
        self._levelup_messages = apply_exp(self.selected_unit, result.get("exp", 0))
        SFX.play("confirm" if result["success"] else "cancel")
        if result.get("killed"):
            # A skill kill can end the battle just like a weapon kill.
            end = self._check_battle_end()
            if end:
                self.phase = end

    def _get_terrain_at(self, x: int, y: int) -> tuple[int, int]:
        """Get terrain def/avoid bonuses"""
        ter = self.map.ter(x, y)
        return (ter.def_bonus, ter.avo_bonus) if ter else (0, 0)

    def _weapon_range(self, unit: Unit) -> tuple[int, int]:
        """(min, max) attack range in tiles for the unit's equipped weapon.
        Prefers the combat dict's "range" (set by items.weapon_to_combat_dict);
        otherwise melee (1), bows 2, tomes 1-2."""
        w = unit.weapon
        if w and w.get("range"):
            return tuple(w["range"])
        if w and w.get("type") == "bow":
            return (2, 2)
        if w and w.get("type") == "tome":
            return (1, 2)
        return (1, 1)

    def _attack_tiles_from(self, origins: set[tuple], unit: Unit) -> set[tuple]:
        """Tiles `unit` can strike from any of `origins`, using the same
        Manhattan distance that target validation uses (bug #4)."""
        rmin, rmax = self._weapon_range(unit)
        return {
            (x, y)
            for mx, my in origins
            for x in range(mx - rmax, mx + rmax + 1)
            for y in range(my - rmax, my + rmax + 1)
            if self.map.in_bounds(x, y) and rmin <= abs(x - mx) + abs(y - my) <= rmax
        }

    def _select_unit_at_cursor(self) -> None:
        """Select unit at cursor position"""
        unit = self._find_unit_at(*self.cursor_pos, [u for u in self.player_units
                                                     if not getattr(u, "escaped", False)])
        if not unit or not unit.is_alive:
            return
        if unit.attacked:
            # Bug #3: a unit that has already acted cannot be selected again.
            self._status_message = f"{unit.name} has already acted this turn."
            SFX.play("cancel")
            return

        self.selected_unit = unit
        all_units = self._units()
        if unit.moved:
            # Bug #3: moved but not attacked -- it may only attack from where
            # it stands, so skip straight to the post-move state (no movement).
            self.movement_tiles = set()
            self.phase = Phase.MOVED
        else:
            self.phase = Phase.SELECTED
            self.movement_tiles = self.map.reachable(unit, all_units)
        self.attack_tiles = self._attack_tiles_from(
            self.movement_tiles or {(unit.x, unit.y)}, unit
        )

        self.portrait_manager.show_portrait(
            unit.uid, PortraitType.HALF_BODY, PortraitEmotion.NEUTRAL, (950, 200)
        )
        
        _ilog("unit_selected", f"{unit.name} at {self.cursor_pos}", phase=self.phase)
        SFX.play("select")

    def _deselect_unit(self) -> None:
        """Deselect current unit"""
        if not self.selected_unit:
            return
        
        self.portrait_manager.hide_portrait(self.selected_unit.uid)
        self.selected_unit = None
        self._levelup_messages = []
        self.movement_tiles.clear()
        self.attack_tiles.clear()
        self.phase = Phase.IDLE
        
        _ilog("unit_deselected", "", phase=self.phase)
        SFX.play("cancel")

    def _move_unit_to_cursor(self) -> None:
        """Ask for confirmation, then walk the selected unit to the cursor tile."""
        if self.phase != Phase.SELECTED or not self.selected_unit:
            return
        if self.cursor_pos not in self.movement_tiles:
            return

        unit, dest = self.selected_unit, self.cursor_pos
        if dest == (unit.x, unit.y):
            title, lines = f"Stay put with {unit.name}?", [f"Remain at ({dest[0]}, {dest[1]})."]
        else:
            steps = len(self.map.find_path(unit, dest, self._units()))
            title = f"Move {unit.name}?"
            lines = [f"From ({unit.x}, {unit.y}) to ({dest[0]}, {dest[1]}).", f"{steps} {'tile' if steps == 1 else 'tiles'} of walking."]
        self._ask_confirm(title, lines,
                          lambda: self._start_walk(unit, dest, lambda: self._finish_player_move(unit, dest)),
                          yes="Move", no="Back")

    def _finish_player_move(self, unit: Unit, dest: tuple) -> None:
        """Runs when the player's unit has finished walking."""
        unit.moved = True
        self.phase = Phase.MOVED
        _ilog("unit_moved", f"{unit.name} to {dest}", phase=self.phase)
        SFX.play("confirm")

        end_phase = self._check_battle_end()
        if end_phase:
            self.selected_unit = None
            self.movement_tiles.clear()
            self.attack_tiles.clear()
            self.phase = end_phase

    # ─── Confirmation window ───
    def _ask_confirm(self, title: str, lines: list, on_yes, yes: str = "Confirm", no: str = "Cancel") -> None:
        """Open the modal yes/no window. Confirm runs `on_yes`; cancel returns
        to whatever the player was doing."""
        self._confirm = {"title": title, "lines": lines, "on_yes": on_yes,
                         "back": self.phase, "yes": yes, "no": no}
        self.phase = Phase.CONFIRM
        SFX.play("select")

    def _answer_confirm(self, key: int) -> None:
        c = self._confirm
        if not c:
            self.phase = Phase.IDLE
            return
        if key in DEFAULT_KEYS["confirm"]:
            self._confirm = None
            self.phase = c["back"]
            c["on_yes"]()
        elif key in DEFAULT_KEYS["cancel"]:
            self._confirm = None
            self.phase = c["back"]
            SFX.play("cancel")

    def _request_end_turn(self) -> None:
        """Ask before ending the player's turn."""
        if self.phase not in (Phase.IDLE, Phase.MOVED):
            return
        waiting = [u for u in self.player_units if u.is_alive and not u.attacked]
        if waiting:
            names = ", ".join(u.name for u in waiting[:6]) + ("..." if len(waiting) > 6 else "")
            count = "1 unit has" if len(waiting) == 1 else f"{len(waiting)} units have"
            lines = [f"{count} not acted yet:", names]
        else:
            lines = ["Every unit has acted."]
        self._ask_confirm(f"End turn {self.turn}?", lines, self._end_turn, yes="End turn", no="Keep playing")

    # ─── Walking animation ───
    WALK_FRAMES_PER_TILE = 7

    def _start_walk(self, unit: Unit, dest: tuple, on_done) -> None:
        """Walk `unit` tile by tile to `dest`, then call `on_done`. The unit's
        real position only changes when it arrives."""
        dest = tuple(dest)
        path = []
        if (unit.x, unit.y) != dest:
            path = self.map.find_path(unit, dest, self._units())
        if not path:
            unit.x, unit.y = dest
            on_done()
            return
        self._move_anim = {"unit": unit, "path": path, "i": 0, "t": 0, "dest": dest,
                           "from": (unit.x, unit.y), "on_done": on_done}
        self._visual_pos[unit.uid] = (float(unit.x), float(unit.y))
        self._walk_tick = 0
        self.phase = Phase.MOVING

    def _update_walk(self) -> None:
        a = self._move_anim
        if not a:
            self.phase = Phase.IDLE
            return
        unit = a["unit"]
        self._walk_tick += 1
        a["t"] += 1
        prev = a["from"] if a["i"] == 0 else a["path"][a["i"] - 1]
        nxt = a["path"][a["i"]]
        f = min(1.0, a["t"] / self.WALK_FRAMES_PER_TILE)
        self._visual_pos[unit.uid] = (prev[0] + (nxt[0] - prev[0]) * f, prev[1] + (nxt[1] - prev[1]) * f)
        self.__dict__.setdefault("_facing", {})[unit.uid] = map_units.facing_of(nxt[0] - prev[0], nxt[1] - prev[1])
        if a["t"] >= self.WALK_FRAMES_PER_TILE:
            a["i"] += 1
            a["t"] = 0
            if a["i"] >= len(a["path"]):
                unit.x, unit.y = a["dest"]
                self._visual_pos.pop(unit.uid, None)
                self._move_anim = None
                a["on_done"]()

    # ─── Combat (player and enemy) ───
    def _start_combat(self, attacker: Unit, target: Unit, atk_sup: list, def_sup: list):
        """Resolve a fight for real, then hand the true strikes to the animator
        so the window shows exactly what happened (and nothing after a death)."""
        ter_def, ter_avo = self._get_terrain_at(target.x, target.y)
        a_def, a_avo = self._get_terrain_at(attacker.x, attacker.y)   # used by the counter
        weather = self.current_weather.as_combat_dict()
        hp0 = (attacker.hp, target.hp)
        was_fleeing = getattr(target, "fleeing", False)
        fc = build_forecast(attacker, target, ter_def, ter_avo, weather_effect=weather,
                            attacker_supporters=atk_sup, defender_supporters=def_sup,
                            atk_terrain_def=a_def, atk_terrain_avo=a_avo)
        result = resolve_combat(attacker, target, ter_def, ter_avo, self.chapter,
                                weather_effect=weather,
                                attacker_supporters=atk_sup, defender_supporters=def_sup,
                                atk_terrain_def=a_def, atk_terrain_avo=a_avo)
        self.combat_animator = CombatAnimator(
            attacker, target, fc or {}, self.assets, self.fmd, self.flg,
            strikes=result.get("strikes", []), atk_hp0=hp0[0], dfd_hp0=hp0[1])
        if self.flow and self.flow.battle:
            self.flow.after_fight(attacker, target, result, was_fleeing, def_sup)
        self.phase = Phase.COMBAT_ANIM
        SFX.play("attack")
        return result

    # ─── Enemy phase: one enemy at a time, walking and fighting on screen ───
    def _tick_statuses(self, units: list) -> None:
        """Start-of-phase status effects (burn/poison damage, durations) for
        the side about to act, with a popup for each."""
        for ev in status_effects.tick_phase_start(units):
            u = ev["unit"]
            if ev["dmg"]:
                self._popups.append({"text": f"-{ev['dmg']}", "pos": (u.x, u.y), "t": 0,
                                     "color": C["red_light"]})
            if ev["expired"]:
                self._popups.append({"text": "cured", "pos": (u.x, u.y), "t": 0,
                                     "color": C["green_light"]})

    def _begin_enemy_phase(self) -> None:
        self._tick_statuses(self.enemy_units)
        if self.flow and self.flow.battle:
            self._enemy_queue = self.flow.begin_enemy_phase()
        else:
            self._enemy_queue = [e for e in self.enemy_units if e.is_alive and e.hp > 0]
        self._enemy_active = True
        self._enemy_delay = 40
        self.selected_unit = None
        self.movement_tiles.clear()
        self.attack_tiles.clear()

    def _finish_enemy_phase(self, end_phase=None) -> None:
        self._enemy_queue = []
        self._enemy_active = False
        self._enemy_delay = 0
        for unit in self.enemy_units:
            unit.moved = unit.attacked = False
        if self.flow and self.flow.battle and end_phase is None:
            self.flow.end_turn()
        self.selected_unit = None
        living = [u for u in self.player_units if u.is_alive and not getattr(u, "escaped", False)]
        if living:
            self.cursor_pos = (living[0].x, living[0].y)
        self.phase = end_phase or self._check_battle_end() or Phase.IDLE
        if self.phase == Phase.IDLE:
            self._tick_statuses(self.player_units)   # start of the player phase

    def _update_enemy_phase(self) -> None:
        if self._enemy_delay > 0:
            self._enemy_delay -= 1
            return
        while self._enemy_queue:
            unit = self._enemy_queue.pop(0)
            if not unit.is_alive or unit.hp <= 0:        # a dead enemy never acts
                continue
            alive_players = [u for u in self.player_units if u.is_alive and u.hp > 0]
            if self.flow and self.flow.battle:
                plan = self.flow.battle.plan(unit, self.current_weather.as_combat_dict())
                if plan["kind"] == "leave":
                    self.flow.battle.execute(unit, plan)
                    self._popups.append({"text": "fled", "pos": (unit.x, unit.y), "t": 0, "color": C["dim"]})
                    end = self._check_battle_end()
                    if end:
                        self._finish_enemy_phase(end)
                        return
                    continue
            else:
                if not alive_players:
                    break
                ai = self.enemy_ais.get(unit.uid)
                if ai is None:
                    ai = self.enemy_ais[unit.uid] = enemy_ai.create_ai(unit.uid, "standard")
                plan = enemy_ai.plan_enemy_turn(unit, ai, alive_players, self.map,
                                                self.enemy_units + self.player_units, self.chapter,
                                                weather_effect=self.current_weather.as_combat_dict())
            if plan["kind"] == "idle":
                continue
            _ilog("enemy_turn", f"{unit.name} {plan['kind']} -> {plan['dest']}")
            self.cursor_pos = (unit.x, unit.y)
            self._start_walk(unit, plan["dest"], lambda u=unit, p=plan: self._enemy_arrived(u, p))
            return
        self._finish_enemy_phase()

    def _enemy_arrived(self, unit: Unit, plan: dict) -> None:
        """An enemy finished walking: attack if it planned to and is still able."""
        target = plan.get("target")
        if (plan["kind"] == "attack" and target is not None
                and unit.is_alive and unit.hp > 0 and target.is_alive and target.hp > 0):
            self.cursor_pos = (target.x, target.y)
            result = self._start_combat(unit, target, plan["atk_supporters"], plan["def_supporters"])
            for line in result["log"]:
                _ilog("enemy_turn", line)
            # The player unit that was attacked earns EXP (was computed, never applied).
            if target.team == "player":
                self._levelup_messages = apply_exp(target, result["exp_defender"])
            return
        self._enemy_delay = 15
        self.phase = Phase.ENEMY

    def _execute_combat(self) -> None:
        """Show the pre-combat forecast for the target at the cursor.

        FIXED — this used to resolve combat immediately on confirm, with no
        preview at all: the player committed to an attack blind, never
        seeing hit%/dmg/crit, whether the weapon triangle or an elemental
        matchup favored them, or that a support bonus was active, despite
        all of that being fully computed by combat.py and Phase.FORECAST
        already existing in the Phase enum for exactly this purpose (see
        ui_constants.py) — it was simply never transitioned into. Renamed
        to reflect its new role; the actual roll now happens in
        `_confirm_forecast()` once the player accepts what's shown.
        """
        if self.phase != Phase.MOVED or not self.selected_unit:
            return

        target = self._find_unit_at(*self.cursor_pos, [u for u in self._targets() if u.is_alive])
        weapon = self.selected_unit.weapon
        is_staff = bool(weapon and weapon.get("type") == "staff")
        if target and is_staff:
            self._status_message = f"{self.selected_unit.name}'s staff can only heal allies."
            SFX.play("cancel")
            return
        if not target:
            # Bug #8: confirm on an empty tile (or the unit's own tile) after
            # moving ends the unit's action. Confirming on an ally does nothing.
            occupant = self._find_unit_at(*self.cursor_pos, self.player_units)
            if is_staff and occupant is not None and occupant is not self.selected_unit and occupant.is_alive:
                self._request_heal(self.selected_unit, occupant)
                return
            if occupant is None or occupant is self.selected_unit:
                u = self.selected_unit
                self._ask_confirm(f"End {u.name}'s action?", ["Wait here without attacking."],
                                  self._wait_selected_unit, yes="Wait", no="Back")
            return

        # Bug #4: the target must be within the weapon's range (Manhattan
        # distance, matching combat.py's counter-attack check).
        rmin, rmax = self._weapon_range(self.selected_unit)
        dist = abs(self.selected_unit.x - target.x) + abs(self.selected_unit.y - target.y)
        if not rmin <= dist <= rmax:
            self._status_message = f"Out of range: {self.selected_unit.name} reaches {rmin}-{rmax} tiles."
            SFX.play("cancel")
            return

        ter_def, ter_avo = self._get_terrain_at(target.x, target.y)
        atk_supporters = self._adjacent_supporters(self.selected_unit, self.player_units)
        def_supporters = self._adjacent_supporters(target, [u for u in self._units() if u.team == target.team])
        a_def, a_avo = self._get_terrain_at(self.selected_unit.x, self.selected_unit.y)
        fc = build_forecast(self.selected_unit, target, ter_def, ter_avo,
                             weather_effect=self.current_weather.as_combat_dict(),
                             attacker_supporters=atk_supporters,
                             defender_supporters=def_supporters,
                             atk_terrain_def=a_def, atk_terrain_avo=a_avo)
        if fc.get("no_weapon"):
            self._status_message = f"{self.selected_unit.name} cannot attack right now."
            SFX.play("cancel")
            return

        self._pending_forecast = fc
        self._pending_target = target
        self._pending_terrain = (ter_def, ter_avo)
        self._pending_supporters = (atk_supporters, def_supporters)
        self._pending_matchup_label = self._describe_matchup(self.selected_unit, target)
        self.phase = Phase.FORECAST
        SFX.play("confirm")

    def _heal_amount(self, healer: Unit) -> int:
        """HP restored by the healer's staff: a base of 10 plus its magic."""
        return 10 + max(0, healer.magic)

    def _request_heal(self, healer: Unit, ally: Unit) -> None:
        """Ask to heal `ally` with the healer's staff (range and HP checked)."""
        if not healer.can_use_weapon():
            self._status_message = f"{healer.name} is silenced and cannot heal."
            SFX.play("cancel")
            return
        rmin, rmax = self._weapon_range(healer)
        dist = abs(healer.x - ally.x) + abs(healer.y - ally.y)
        if not rmin <= dist <= rmax:
            self._status_message = f"Out of range: {healer.name}'s staff reaches {rmin}-{rmax} tiles."
            SFX.play("cancel")
            return
        if ally.hp >= ally.max_hp:
            self._status_message = f"{ally.name} is already at full health."
            SFX.play("cancel")
            return
        amount = min(self._heal_amount(healer), ally.max_hp - ally.hp)
        self._ask_confirm(
            f"Heal {ally.name}?",
            [f"{healer.name} restores {amount} HP.", f"{ally.hp}/{ally.max_hp}  ->  {ally.hp + amount}/{ally.max_hp}"],
            lambda: self._do_heal(healer, ally, amount), yes="Heal", no="Back")

    def _do_heal(self, healer: Unit, ally: Unit, amount: int) -> None:
        ally.hp = min(ally.max_hp, ally.hp + amount)
        w = healer.weapon
        if w and w.get("uses") is not None:
            w["uses"] = max(0, w["uses"] - 1)
        self._popups.append({"text": f"+{amount}", "pos": (ally.x, ally.y), "t": 0, "color": C["green_light"]})
        self._status_message = f"{healer.name} healed {ally.name} for {amount} HP."
        healer.attacked = True
        self._levelup_messages = apply_exp(healer, 10)
        _ilog("heal", f"{healer.name} -> {ally.name} +{amount}", phase=self.phase)
        SFX.play("confirm")
        self._deselect_unit()

    def _wait_selected_unit(self) -> None:
        """End the selected unit's action after it has moved (bug #8).
        Cancel after a move does not undo the move, so this is how a moved
        unit stands down without attacking."""
        self.selected_unit.attacked = True
        self._deselect_unit()

    def _describe_matchup(self, attacker: Unit, defender: Unit) -> str:
        """One-line, player-facing explanation of *why* the weapon-triangle/
        elemental bonus in the forecast is what it is -- the numbers alone
        (weapon_triangle_bonus() returning +1/0/-1) were already correct,
        just never surfaced anywhere a player could see them."""
        import combat as _combat
        aw, dw = attacker.weapon, defender.weapon
        if not aw or not dw:
            return ""
        bonus = _combat.weapon_triangle_bonus(aw, dw)
        atype, dtype = aw.get("type", "?").capitalize(), dw.get("type", "?").capitalize()
        if aw.get("type") == "tome" and dw.get("type") == "tome":
            ael, del_ = aw.get("element", "?"), dw.get("element", "?")
            label = f"{str(ael).capitalize()} vs {str(del_).capitalize()}"
        else:
            label = f"{atype} vs {dtype}"
        if bonus > 0:
            return f"{label} — Advantage!"
        if bonus < 0:
            return f"{label} — Disadvantage"
        return f"{label} — Neutral"

    def _confirm_forecast(self) -> None:
        """Resolve the attack the player confirmed in the forecast window. The
        combat window then replays the real result."""
        if self.phase != Phase.FORECAST or not self.selected_unit or not self._pending_target:
            return

        target = self._pending_target
        atk_supporters, def_supporters = self._pending_supporters
        attacker = self.selected_unit
        attacker.attacked = True

        result = self._start_combat(attacker, target, atk_supporters, def_supporters)
        self._levelup_messages = apply_exp(attacker, result["exp_attacker"])

        emotion = PortraitEmotion.HAPPY if target.is_alive else PortraitEmotion.SAD
        self.portrait_manager.set_emotion(attacker.uid, emotion)

        _ilog("combat_resolved", f"{attacker.name} vs {target.name}", phase=self.phase)
        self._pending_forecast = self._pending_target = None

    def _cancel_forecast(self) -> None:
        """Back out of the forecast preview without attacking."""
        self.phase = Phase.MOVED
        self._pending_forecast = self._pending_target = None
        SFX.play("cancel")

    # ─── Base Camp (between-mission hub) ───
    # See base_camp.py's module docstring for why this exists. Minimal
    # text-list UI, same style as the difficulty-select and forecast
    # screens above: a roster list, then per-unit Promote/Equip/Bonds tabs,
    # then a dialogue view for support conversations.

    def _camp_roster(self) -> list[Unit]:
        """Every unit in the persistent campaign roster, sorted for a
        stable display order (campaign_roster is a dict, so iteration
        order isn't guaranteed to match anything a player would expect)."""
        return [self.campaign_roster[cid] for cid in sorted(self.campaign_roster.keys())]

    def _process_base_camp_input(self, key: int) -> None:
        if self._camp_mode == "dialogue":
            if key in DEFAULT_KEYS["confirm"] or key in DEFAULT_KEYS["cancel"]:
                self._camp_dialogue_index += 1
                if self._camp_dialogue_index >= len(self._camp_dialogue_lines):
                    self._camp_mode = "unit"
                    self._camp_dialogue_lines = []
                    self._camp_dialogue_index = 0
            return

        if self._camp_mode == "roster":
            roster = self._camp_roster()
            if not roster:
                return
            if key in DEFAULT_KEYS["up"]:
                self._camp_roster_cursor = (self._camp_roster_cursor - 1) % len(roster)
            elif key in DEFAULT_KEYS["down"]:
                self._camp_roster_cursor = (self._camp_roster_cursor + 1) % len(roster)
            elif key in DEFAULT_KEYS["confirm"]:
                self._camp_unit = roster[self._camp_roster_cursor]
                self._camp_tab = 0
                self._camp_option_cursor = 0
                self._camp_message = ""
                self._camp_mode = "unit"
            elif key in DEFAULT_KEYS["end_turn"]:
                # Leave camp -- this is what actually advances the
                # campaign now (see Phase.VICTORY's confirm handler above).
                next_chapter = self.chapter + 1
                if next_chapter <= CHAPTER_COUNT:
                    self.start_chapter(next_chapter)
                else:
                    # Final chapter cleared: say what became of everyone.
                    permadeath = get_settings(self.difficulty).permadeath_mode
                    self._epilogue = epilogue.entries(self.campaign_roster, permadeath)
                    self._epilogue_page = 0
                    self.phase = Phase.EPILOGUE
                    SFX.play("confirm")
            elif key in DEFAULT_KEYS["save"]:
                self._camp_message = self._quicksave()
            return

        if self._camp_mode == "unit":
            if key in DEFAULT_KEYS["cancel"]:
                self._camp_mode = "roster"
                self._camp_message = ""
                return
            if key in DEFAULT_KEYS["left"]:
                self._camp_tab = (self._camp_tab - 1) % 4
                self._camp_option_cursor = 0
                self._camp_message = ""
                return
            if key in DEFAULT_KEYS["right"]:
                self._camp_tab = (self._camp_tab + 1) % 4
                self._camp_option_cursor = 0
                self._camp_message = ""
                return

            unit = self._camp_unit
            if self._camp_tab == 0:
                options = base_camp.list_promotion_options(unit)
            elif self._camp_tab == 1:
                options = base_camp.list_equippable(unit)
            elif self._camp_tab == 2:
                options = base_camp.list_bond_partners(unit, self._camp_roster())
            else:
                # FIXED — items.get_shop_inventory(chapter) was a complete,
                # correct per-chapter catalog with real prices that
                # nothing anywhere ever called; there was also no gold
                # concept anywhere in the game before this session. See
                # shop.py's module docstring.
                options = shop.list_shop_items(self.chapter)

            if not options:
                return
            if key in DEFAULT_KEYS["up"]:
                self._camp_option_cursor = (self._camp_option_cursor - 1) % len(options)
            elif key in DEFAULT_KEYS["down"]:
                self._camp_option_cursor = (self._camp_option_cursor + 1) % len(options)
            elif key in DEFAULT_KEYS["confirm"]:
                self._confirm_camp_action(unit, options)

    def _confirm_camp_action(self, unit: Unit, options: list) -> None:
        i = self._camp_option_cursor
        if self._camp_tab == 0:  # Promote
            opt = options[i]
            if not opt.eligible:
                self._camp_message = opt.reason
                return
            ok, msg = base_camp.promote(unit, opt.class_id)
            self._camp_message = msg
            SFX.play("confirm" if ok else "cancel")
        elif self._camp_tab == 1:  # Equip
            index, _item = options[i]
            ok, msg = base_camp.equip(unit, index)
            self._camp_message = msg
            SFX.play("confirm" if ok else "cancel")
        elif self._camp_tab == 2:  # Bonds
            ally, _achieved, has_more = options[i]
            if not has_more:
                self._camp_message = f"No new conversation available with {ally.name} yet."
                SFX.play("cancel")
                return
            convo = base_camp.have_conversation(unit, ally)
            if convo is None:
                self._camp_message = f"No new conversation available with {ally.name} yet."
                SFX.play("cancel")
                return
            self._camp_dialogue_lines = [f"{line.speaker}: {line.text}" for line in convo.dialogue]
            self._camp_dialogue_header = f"{convo.character_1_name} & {convo.character_2_name} — {convo.location}"
            self._camp_dialogue_index = 0
            self._camp_mode = "dialogue"
            SFX.play("confirm")
        else:  # Shop
            item = options[i]
            ok, msg, new_gold = shop.buy_item(self.gold, unit, item)
            self.gold = new_gold
            self._camp_message = msg
            SFX.play("confirm" if ok else "cancel")

    def _end_turn(self) -> None:
        """End player turn"""
        if self.phase not in (Phase.IDLE, Phase.MOVED):
            return
        
        for unit in self.player_units:
            unit.moved = unit.attacked = False
        # FIXED — LearnedSkill.cooldown (units.py) was set by skill use
        # (see skill_combat.use_skill()) but nothing anywhere ever ticked
        # it back down, so a skill used once would have stayed on
        # cooldown for the rest of the chapter. Once per full turn cycle,
        # matching the same turn-based cadence combat itself uses.
        skill_combat.tick_cooldowns(self.player_units + self.enemy_units)
        
        self.portrait_manager.clear_all()
        if self.flow and self.flow.battle:
            self.flow.end_player_phase()
            end = self._check_battle_end()
            if end:
                self.phase = end
                return
            for line in self.flow.ally_phase(self.current_weather.as_combat_dict()):
                _ilog("ally_turn", line)
            end = self._check_battle_end()
            if end:
                self.phase = end
                return
        else:
            self.turn += 1
        self.phase = Phase.ENEMY
        self._begin_enemy_phase()
        
        _ilog("turn_ended", f"Turn {self.turn}", phase=self.phase)
        SFX.play("end_turn")

    def _show_profile(self) -> None:
        """Show character profile"""
        if not self.selected_unit:
            return
        self.phase = Phase.STAT
        self.portrait_manager.clear_all()
        _ilog("profile_opened", self.selected_unit.name, phase=self.phase)
        SFX.play("menu_confirm")

    def _current_profile_tab(self) -> int:
        """0=Stats 1=Biography 2=Family 3=Supports, matching
        CharacterProfilePanel._draw_tabs()'s own tab order."""
        p = self.profile_panel
        if p.show_biography:
            return 1
        if p.show_family:
            return 2
        if p.show_supports:
            return 3
        return 0

    def _set_profile_tab(self, index: int) -> None:
        p = self.profile_panel
        p.show_biography = index == 1
        p.show_family = index == 2
        p.show_supports = index == 3

    def _close_profile(self) -> None:
        """Close profile"""
        self.phase = Phase.IDLE
        # Bug #13: closing the profile also drops the selection and its tiles.
        self.selected_unit = None
        self.movement_tiles.clear()
        self.attack_tiles.clear()
        self.portrait_manager.clear_all()
        SFX.play("cancel")

    def _move_cursor(self, direction: str) -> None:
        """Move cursor, clamped to the map (bug #6)."""
        dx, dy = CURSOR_MOVES[direction]
        x = self.cursor_pos[0] + dx
        y = self.cursor_pos[1] + dy
        if self.map:
            x = min(max(x, 0), self.map.width - 1)
            y = min(max(y, 0), self.map.height - 1)
        self.cursor_pos = (x, y)

    def handle_input(self, event: pygame.event.Event) -> None:
        """Handle user input"""
        if event.type != pygame.KEYDOWN:
            return
        
        key = event.key

        if self.phase == Phase.CONFIRM:
            self._answer_confirm(key)
            return
        if self.phase in (Phase.MOVING, Phase.ENEMY, Phase.COMBAT_ANIM):
            return   # animations and the enemy turn play out on their own
        
        # FIXED — Phase.TITLE had zero input handling anywhere in this
        # method, the same bug category as the Phase.ENEMY freeze fixed
        # earlier: TacticsGame.__init__() sets self.phase = Phase.TITLE,
        # and a real player pressing any key there did nothing at all —
        # permanently stuck at the title screen, never reaching
        # start_chapter() outside of direct test calls. main_menu.py's
        # own MainMenu/MenuState logic is complete and correct (verified
        # separately), but nothing here ever used it. This wires the
        # minimal path to make the game actually playable from the title
        # screen — confirm starts Chapter 1 directly — rather than
        # building full menu navigation (difficulty select, save slots,
        # a chapter-select screen using MainMenu's own state machine).
        # That's real, separate UI work, not attempted here, same as the
        # roster-selection screen flagged earlier this session.
        if self.phase == Phase.CAMPAIGN and self.flow:
            self.flow.handle(key)
            return

        if self.phase == Phase.TITLE:
            if key in DEFAULT_KEYS["confirm"]:
                # The title now opens the campaign menu; the old five chapters are its last entry.
                self.flow = CampaignFlow(self)
                self.flow.open_menu()
                return
            if False:
                # FIXED — this used to jump straight into start_chapter(1)
                # with self.difficulty hardcoded to NORMAL at __init__, so
                # the four fully-implemented difficulty tiers in
                # difficulty.py (Easy/Normal/Hard/Lunatic, each with real
                # enemy-scaling and permadeath settings) and main_menu.py's
                # complete-but-never-imported difficulty menu were both
                # unreachable from actual play. Routes through a minimal
                # difficulty-select screen instead of wiring in the full
                # MainMenu state machine (save slots, credits, etc. remain
                # real, separate UI work).
                self._difficulty_cursor = 1  # index into _DIFFICULTY_CHOICES, default Normal
                self.phase = Phase.SETTINGS
            elif key in DEFAULT_KEYS["load"]:
                self._status_message = self._quickload()
            return

        if self.phase == Phase.SETTINGS:
            if key in DEFAULT_KEYS["up"]:
                self._difficulty_cursor = (self._difficulty_cursor - 1) % len(_DIFFICULTY_CHOICES)
            elif key in DEFAULT_KEYS["down"]:
                self._difficulty_cursor = (self._difficulty_cursor + 1) % len(_DIFFICULTY_CHOICES)
            elif key in DEFAULT_KEYS["confirm"]:
                self.difficulty = _DIFFICULTY_CHOICES[self._difficulty_cursor]
                _ilog("difficulty_selected", self.difficulty.value, phase=self.phase)
                # Bug #9: a new game is a fresh game. Clear everything that
                # carried over from a previous run (roster, gold, seen
                # cutscenes, and the transient per-run UI/battle state).
                self.campaign_roster = {}
                self.gold = 500
                self._cutscenes_seen = set()
                self._camp_message = ""
                self._status_message = ""
                self._levelup_messages = []
                self.selected_unit = None
                self.movement_tiles = set()
                self.attack_tiles = set()
                self.start_chapter(1)
            elif key in DEFAULT_KEYS["cancel"]:
                self.phase = Phase.TITLE
            return
        
        # FIXED — same category as Phase.TITLE above: Phase.VICTORY and
        # Phase.DEFEAT could now be reached (see _check_battle_end()), but
        # had no input handling either, which would've just traded one
        # freeze for another. Minimal on purpose: victory advances to the
        # next chapter if one exists, defeat returns to the title screen
        # to try again. Neither saves progress or shows a real results
        # screen — that's the same "real, separate UI work" scoping as
        # the title-screen fix.
        if self.phase == Phase.VICTORY and self.flow:
            if key in DEFAULT_KEYS["confirm"]:
                self.flow.victory()
            return
        if self.phase == Phase.DEFEAT and self.flow:
            if key in DEFAULT_KEYS["confirm"]:
                self.flow.defeat()
            return

        if self.phase == Phase.VICTORY:
            if key in DEFAULT_KEYS["confirm"]:
                # FIXED — this used to go straight to start_chapter(next),
                # meaning promotion.py's apply_promotion(), equipping any
                # weapon other than a unit's spawn default, and ever
                # actually granting/seeing a support conversation were all
                # unreachable in real play (see base_camp.py's module
                # docstring and MAINTENANCE_LOG.md). Route through the
                # base camp hub first; leaving it is what actually starts
                # the next chapter now (see Phase.BASE_CAMP's "leave" key).
                self._camp_mode = "roster"
                self._camp_roster_cursor = 0
                self._camp_message = ""
                self.gold += 100 * self.chapter  # simple chapter-scaled reward
                self.phase = Phase.BASE_CAMP
            return

        if self.phase == Phase.BASE_CAMP:
            self._process_base_camp_input(key)
            return
        
        if self.phase == Phase.EPILOGUE:
            if key in DEFAULT_KEYS["confirm"]:
                self._epilogue_page += 1
                if self._epilogue_page >= ui_screens.epilogue_pages(self):
                    self.phase = Phase.TITLE
            return

        if self.phase == Phase.DEFEAT:
            if key in DEFAULT_KEYS["confirm"]:
                self.phase = Phase.TITLE
            return
        
        # Map phase
        if self.phase == Phase.FORECAST:
            if key in DEFAULT_KEYS["confirm"]:
                self._confirm_forecast()
            elif key in DEFAULT_KEYS["cancel"]:
                self._cancel_forecast()
            return

        if self.phase in (Phase.IDLE, Phase.SELECTED, Phase.MOVED):
            if any(key in DEFAULT_KEYS[d] for d in CURSOR_MOVES):
                for direction in CURSOR_MOVES:
                    if key in DEFAULT_KEYS[direction]:
                        self._move_cursor(direction)
                        break
            elif key in DEFAULT_KEYS["confirm"]:
                (self._select_unit_at_cursor, self._move_unit_to_cursor,
                 self._execute_combat)[
                    {Phase.IDLE: 0, Phase.SELECTED: 1, Phase.MOVED: 2}[self.phase]
                ]()
            elif key in DEFAULT_KEYS["cancel"]:
                self._deselect_unit()
            elif key in DEFAULT_KEYS["end_turn"]:
                self._request_end_turn()
            elif key in DEFAULT_KEYS["enemy_range"]:
                self._show_enemy_range = not self._show_enemy_range
                self._status_message = "Enemy range: " + ("ON" if self._show_enemy_range else "OFF")
                SFX.play("select")
            elif key in DEFAULT_KEYS["stat"] and self.selected_unit:
                self._show_profile()
            elif key in DEFAULT_KEYS["inventory"] and self.selected_unit:
                # FIXED — "inventory" was bound in DEFAULT_KEYS but had no
                # handler anywhere; combined with items.py's effect/
                # effect_amount previously being dropped during Unit
                # construction (see items.item_id_to_combat_dict()'s fix)
                # and there being no use_item() function at all, a
                # Vulnerary in a real Unit.inventory was unusable start to
                # finish. Phase.INVENTORY existed in the enum, unused.
                self._inv_cursor = 0
                self._inv_message = ""
                self.phase = Phase.INVENTORY
            elif key in DEFAULT_KEYS["talk"] and self.flow and self.flow.battle and self.selected_unit:
                self._status_message = self.flow.talk(self.selected_unit)
                self._deselect_unit()
                end = self._check_battle_end()
                if end:
                    self.phase = end
            elif key in DEFAULT_KEYS["sentiment"] and self.flow and self.flow.battle and self.phase == Phase.IDLE:
                self.flow._sentiment(next_after=False)
                self.phase = Phase.CAMPAIGN
            elif key in DEFAULT_KEYS["save"] and self.flow and self.flow.battle:
                self._status_message = self.flow.suspend()
            elif key in DEFAULT_KEYS["save"]:
                # FIXED — self.save_state = SaveState() was created in
                # __init__ but .save()/.load() were never called from
                # anywhere. See _quicksave()'s docstring for scope.
                self._status_message = self._quicksave()
            elif key in DEFAULT_KEYS["skills"] and self.selected_unit and self.phase == Phase.MOVED:
                # FIXED — skill_combat.py's whole module docstring: Unit.
                # get_equipped_skill() worked once fixed, LearnedSkill.
                # cooldown was tracked and persisted, skills.py had rich
                # damage/healing/status Skill definitions -- and nothing
                # anywhere ever called any of it. "skills" was bound in
                # DEFAULT_KEYS with no handler. Immediate-resolution
                # action on whichever unit is at the cursor (ally for a
                # healing skill, enemy for an offensive one), same minimal
                # style as the inventory-use action above rather than a
                # separate forecast/preview screen.
                self._use_skill_at_cursor()
        
        # Inventory phase — use a consumable on the selected unit
        elif self.phase == Phase.INVENTORY:
            usable = [(i, it) for i, it in enumerate(self.selected_unit.inventory) if it.get("effect")]
            if key in DEFAULT_KEYS["cancel"]:
                # Bug #3: a moved unit must not return to SELECTED (that would allow a second move).
                self.phase = Phase.MOVED if self.selected_unit.moved else Phase.IDLE
                self._inv_message = ""
            elif usable and key in DEFAULT_KEYS["up"]:
                self._inv_cursor = (self._inv_cursor - 1) % len(usable)
            elif usable and key in DEFAULT_KEYS["down"]:
                self._inv_cursor = (self._inv_cursor + 1) % len(usable)
            elif usable and key in DEFAULT_KEYS["confirm"]:
                import items as _items
                index, _item = usable[self._inv_cursor]
                ok, msg = _items.use_item(self.selected_unit, index)
                self._inv_message = msg
                SFX.play("confirm" if ok else "cancel")
                self._inv_cursor = 0

        # Profile phase
        elif self.phase == Phase.STAT:
            if key in DEFAULT_KEYS["cancel"]:
                self._close_profile()
            elif key in DEFAULT_KEYS["bio"]:
                self._set_profile_tab(1)
            elif key in DEFAULT_KEYS["family"]:
                self._set_profile_tab(2)
            elif key in DEFAULT_KEYS["left"] or key in DEFAULT_KEYS["right"]:
                # FIXED — the Supports tab (CharacterProfilePanel's
                # _draw_support_list(), now with correct rank math -- see
                # its fix) had no key binding at all: DEFAULT_KEYS has no
                # spare key for it, and forcing it onto an unrelated
                # binding (e.g. "skills", which belongs to a different,
                # not-yet-built skills panel) would just move the same
                # problem elsewhere. Cycling all 4 tabs with Left/Right
                # reaches every tab, including Supports, without claiming
                # a key that means something else.
                current = self._current_profile_tab()
                step = -1 if key in DEFAULT_KEYS["left"] else 1
                self._set_profile_tab((current + step) % 4)
        
        # Cutscene phase
        elif self.phase == Phase.CUTSCENE:
            if key in DEFAULT_KEYS["confirm"]:
                self.cutscene_player.advance()
            elif key in DEFAULT_KEYS["cancel"]:
                self.cutscene_player.skip()

    def update(self) -> None:
        """Update game state"""
        if self.phase == Phase.COMBAT_ANIM and self.combat_animator:
            if self.combat_animator.done:
                if self._enemy_active:
                    end = self._check_battle_end()
                    if end:
                        self._finish_enemy_phase(end)
                    else:
                        self._enemy_delay = 25
                        self.phase = Phase.ENEMY
                else:
                    self.selected_unit = None
                    self.movement_tiles.clear()
                    self.attack_tiles.clear()
                    self.phase = self._check_battle_end() or Phase.IDLE
        elif self.phase == Phase.MOVING:
            self._update_walk()
        elif self.phase == Phase.CUTSCENE:
            self.cutscene_player.update()
            if self.cutscene_player.done:
                self.phase = Phase.IDLE
                self.portrait_manager.clear_all()
        elif self.phase == Phase.ENEMY:
            self._update_enemy_phase()

        for p in self._popups:
            p["t"] += 1
        self._popups = [p for p in self._popups if p["t"] < 55]

        self.portrait_manager.update()

    def _check_battle_end(self) -> Optional[Phase]:
        """
        FIXES a severe, previously-hidden gap: Phase.VICTORY, Phase.DEFEAT,
        and Phase.CHAPTER_END all exist in the Phase enum, and
        map_engine.ChapterMap already has a real, ready-to-use
        check_objectives() method (built on Objective.is_complete(), which
        itself had two real bugs -- see map_engine.py's fixes) -- but
        nothing anywhere in this codebase ever called check_objectives()
        or set any of those three phases. There was no way for a battle to
        ever end: defeating every enemy or reaching a seize tile did
        nothing, and losing every player unit did nothing either. The game
        would just continue in Phase.IDLE forever regardless of outcome.

        Checked here rather than every call site individually: defeat
        takes priority over victory (if the last player unit dies while
        also defeating the last enemy, that's still a loss -- no one's
        left to claim the win). Returns None (meaning "keep going") if
        neither condition is met, so callers can write
        `self.phase = self._check_battle_end() or Phase.IDLE`.
        """
        if self.flow and self.flow.battle:
            return self.flow.battle_result()
        if self.player_units and all(not u.is_alive for u in self.player_units):
            _ilog("battle_defeat", f"Chapter {self.chapter} failed", phase=Phase.DEFEAT)
            return Phase.DEFEAT
        if self.map and self.map.check_objectives(self.player_units, self.enemy_units):
            _ilog("battle_victory", f"Chapter {self.chapter} cleared", phase=Phase.VICTORY)
            return Phase.VICTORY
        return None

    def _draw_base_camp(self) -> None:
        ui_screens.draw_base_camp(self)

    def draw(self) -> None:
        """Render game"""
        self.screen.fill(C["bg"])
        
        if self.phase == Phase.CAMPAIGN and self.flow:
            self.flow.draw(self.screen)
        elif self.phase == Phase.TITLE:
            ui_screens.draw_title(self)
        elif self.phase == Phase.SETTINGS:
            ui_screens.draw_difficulty(self, _DIFFICULTY_CHOICES, _DIFFICULTY_BLURBS)
        elif self.phase == Phase.VICTORY:
            ui_screens.draw_victory(self)
        elif self.phase == Phase.DEFEAT:
            ui_screens.draw_defeat(self)
        elif self.phase == Phase.EPILOGUE:
            ui_screens.draw_epilogue(self)
        elif self.phase in (Phase.IDLE, Phase.SELECTED, Phase.MOVED, Phase.MOVING, Phase.ENEMY, Phase.CONFIRM):
            # The map is centred in the area left of the right-hand column
            # (see ui_constants._map_origin) and every piece of HUD text -
            # unit card, terrain, weather, status and level-up messages -
            # is laid out in that column by draw_battle_sidebar(), so
            # nothing is blitted over tiles, units or their labels.
            # (portrait_manager.draw() is deliberately not called here: the
            # half-body portrait _select_unit_at_cursor() requests at a
            # fixed (950, 200) lands on top of the map; the sidebar's unit
            # card shows the portrait instead.)
            from ui_panel import draw_battle_sidebar
            self._draw_map()
            self._draw_units()
            draw_battle_sidebar(self, self.screen)
            if self.phase == Phase.CONFIRM and self._confirm:
                c = self._confirm
                self._draw_modal(c["title"], [(ln, C["white"]) for ln in c["lines"]], c["yes"], c["no"])
            elif self._enemy_active and self.phase in (Phase.ENEMY, Phase.MOVING):
                self._draw_banner("The enemy moves", C["red_light"])
        elif self.phase == Phase.COMBAT_ANIM:
            from ui_panel import draw_battle_sidebar
            self._draw_map()
            self._draw_units()
            draw_battle_sidebar(self, self.screen)
            self.combat_animator.draw(self.screen, self.fsm)
            if self._enemy_active:
                self._draw_banner("The enemy moves", C["red_light"])
        elif self.phase == Phase.FORECAST:
            # FIXED — Phase.FORECAST existed in the Phase enum but was
            # never entered or drawn; see _execute_combat()'s docstring.
            # The readout goes in the sidebar (it used to be drawn at
            # (40, 40) over the map and unit labels); on the map itself
            # only the target's tile is marked.
            from ui_panel import draw_battle_sidebar
            from ui_constants import _map_origin
            self._draw_map()
            self._draw_units()
            target = self._pending_target
            fc = self._pending_forecast or {}
            if target and fc:
                tile_size, ox, oy = self._view()
                box = pygame.Rect(ox + target.x * tile_size, oy + target.y * tile_size, tile_size, tile_size)
                pygame.draw.rect(self.screen, C["black"], box.inflate(4, 4), 6)
                pygame.draw.rect(self.screen, C["red_light"], box, 3)
            # the forecast window holds the numbers; the sidebar keeps the unit
            draw_battle_sidebar(self, self.screen)
            if target and fc and self.selected_unit:
                ui_screens.draw_forecast(self, self.selected_unit, target, fc, self._pending_matchup_label,
                                         self._pending_supporters)
        elif self.phase == Phase.BASE_CAMP:
            self._draw_base_camp()
        elif self.phase == Phase.INVENTORY:
            # FIXED — see handle_input()'s Phase.INVENTORY comment for why
            # this screen (and items.use_item()) didn't exist before.
            # Listed in the sidebar rather than over the map.
            from ui_panel import draw_battle_sidebar
            self._draw_map()
            self._draw_units()
            unit = self.selected_unit
            lines = [(f"{unit.name}'s items", C["gold"])]
            usable = [(i, it) for i, it in enumerate(unit.inventory) if it.get("effect")]
            if not usable:
                lines.append(("Nothing here can be used.", C["dim"]))
            for i, (_index, item) in enumerate(usable):
                color = C["gold"] if i == self._inv_cursor else C["white"]
                lines.append((f"{'> ' if i == self._inv_cursor else '  '}{item.get('name')}", color))
            if self._inv_message:
                lines.append((self._inv_message, C["gold"]))
            lines.append(("Z: use it     X: go back", C["dim"]))
            draw_battle_sidebar(self, self.screen, lines)
        elif self.phase == Phase.STAT:
            if self.selected_unit:
                self.profile_panel.sprite_cache = self.sprite_cache
                self.profile_panel.draw(self.selected_unit, self.screen)
        elif self.phase == Phase.CUTSCENE:
            self.cutscene_player.draw(self.screen)

    def _unit_ranges(self, unit: Unit) -> tuple[set, set]:
        """(tiles the unit can stop on, tiles it can hit from there) for any
        unit, from where it stands now. Cached until something moves."""
        all_units = self._units()
        key = (unit.uid, unit.x, unit.y, tuple(sorted((u.uid, u.x, u.y) for u in all_units if u.is_alive)))
        hit = self._range_cache.get(key)
        if hit is None:
            if len(self._range_cache) > 200:
                self._range_cache.clear()
            reach = self.map.reachable(unit, all_units)
            hit = (reach, self._attack_tiles_from(reach, unit))
            self._range_cache[key] = hit
        return hit

    def _enemy_threat_tiles(self) -> set:
        """Every tile any living enemy could attack next turn."""
        tiles: set = set()
        for e in self.enemy_units:
            if e.is_alive and e.hp > 0:
                tiles |= self._unit_ranges(e)[1]
        return tiles

    def _draw_banner(self, text: str, color) -> None:
        """A heraldic ribbon across the top of the map."""
        ui_screens.draw_banner(self, text)

    def _draw_modal(self, title: str, lines: list, yes: str, no: str) -> None:
        """Centered confirmation window over the map: title, detail lines and
        the two buttons with their keys."""
        ui_screens.draw_modal(self, title, lines, yes, no)

    def _draw_map(self) -> None:
        """Draw map tiles, range highlights and the cursor"""
        if not self.map:
            return

        from ui_constants import _map_origin
        from map_engine import TERRAIN

        tile_size, ox, oy = self._view()
        baked = self.flow.map_surface(tile_size) if (self.flow and self.flow.battle) else None
        if baked is not None:
            self.screen.set_clip(self.flow.view(self.screen, self.map.width, self.map.height)[3])

        # Terrain: real tiles from the tile sheet (SpriteCache.tile_surf ->
        # assets.get_tile, keyed by TerrainDef.tile_id). Terrain the sheet
        # has no art for (village, fort, wall, ...) is drawn as a labelled
        # TERRAIN_COLORS plate on a grass tile instead.
        plate_colors = {"village": (196, 150, 84), "door": (150, 100, 50),
                        "stairs": (170, 170, 190), "road": (170, 140, 90)}
        grass = self.sprite_cache.tile_surf("grass", tile_size)
        if baked is not None:
            self.screen.blit(baked, (ox, oy))
        for y in (range(0) if baked is not None else range(self.map.height)):
            for x in range(self.map.width):
                ter_key = self.map.grid[y][x]
                px, py = ox + x * tile_size, oy + y * tile_size
                # Position-derived variant: stable from frame to frame.
                variant = ((x * 73856093) ^ (y * 19349663)) >> 4
                tile = self.sprite_cache.tile_surf(ter_key, tile_size, variant)
                if tile:
                    self.screen.blit(tile, (px, py))
                else:
                    color = TERRAIN_COLORS.get(ter_key, plate_colors.get(ter_key, (100, 100, 100)))
                    if grass:
                        self.screen.blit(grass, (px, py))
                        inset = max(2, tile_size // 7)
                    else:
                        inset = 0
                    plate = pygame.Rect(px + inset, py + inset, tile_size - 2 * inset, tile_size - 2 * inset)
                    pygame.draw.rect(self.screen, color, plate, border_radius=inset // 2)
                    if inset:
                        pygame.draw.rect(self.screen, C["black"], plate, 2, border_radius=inset // 2)
                    ter = TERRAIN.get(ter_key)
                    if ter and tile_size >= 48:
                        label, _ = self.fsm.render(ter.name, fgcolor=C["white"], size=11)
                        self.screen.blit(label, (plate.centerx - label.get_width() // 2, plate.y + 4))
                pygame.draw.rect(self.screen, (28, 44, 20), (px, py, tile_size, tile_size), 1)

        # Fog and night: what the army cannot see is dimmed.
        seen = self.flow.battle.visible() if baked is not None else None
        if seen is not None:
            shade = pygame.Surface((tile_size, tile_size), pygame.SRCALPHA)
            shade.fill((10, 10, 24, 150))
            for y in range(self.map.height):
                for x in range(self.map.width):
                    if (x, y) not in seen:
                        self.screen.blit(shade, (ox + x * tile_size, oy + y * tile_size))

        # Range highlights: translucent fill plus a solid edge, so they
        # read clearly on textured tiles. Blue = where the unit can move,
        # red = what it can attack (from any reachable tile while choosing
        # a move; from where it stands once it has moved).
        overlays = self.__dict__.setdefault("_range_overlays", {})

        def overlay(kind: str) -> pygame.Surface:
            key = (kind, tile_size)
            if key not in overlays:
                surf = pygame.Surface((tile_size, tile_size), pygame.SRCALPHA)
                surf.fill(C[f"{kind}_fill"])
                pygame.draw.rect(surf, (*C[f"{kind}_edge"], 235), (1, 1, tile_size - 2, tile_size - 2), 2)
                overlays[key] = surf
            return overlays[key]

        shown = self._confirm["back"] if (self.phase == Phase.CONFIRM and self._confirm) else self.phase
        if shown == Phase.SELECTED:
            move_tiles = self.movement_tiles
            attack_tiles = {t for t in self.attack_tiles if t not in self.movement_tiles}
        elif shown == Phase.MOVED:
            move_tiles = set()
            attack_tiles = self.attack_tiles
            # After moving, show only what can be hit from where the unit
            # now stands (self.attack_tiles may still hold the pre-move
            # "anywhere I could have reached" set).
            unit = self.selected_unit
            if unit is not None and hasattr(self, "_attack_tiles_from"):
                attack_tiles = self._attack_tiles_from({(unit.x, unit.y)}, unit)
        else:
            move_tiles = attack_tiles = set()
            # Hovering a unit (nothing selected) previews its reach, any team.
            if shown == Phase.IDLE and not self._enemy_active:
                hovered = next((u for u in self._units()
                                if u.is_alive and (u.x, u.y) == tuple(self.cursor_pos)), None)
                if hovered is not None:
                    move_tiles, hit = self._unit_ranges(hovered)
                    attack_tiles = hit - move_tiles
        danger = (self._enemy_threat_tiles()
                  if self._show_enemy_range and shown in (Phase.IDLE, Phase.SELECTED, Phase.MOVED) else set())
        for kind, tiles in (("atk", danger - set(move_tiles)), ("move", move_tiles), ("atk", attack_tiles)):
            for x, y in tiles:
                if self.map.in_bounds(x, y):
                    self.screen.blit(overlay(kind), (ox + x * tile_size, oy + y * tile_size))

        # Campaign objective tiles: X ground to take or hold, Z the way out.
        if baked is not None:
            b = self.flow.battle
            for tiles, col in ((b.x_tiles, C["gold"]), (b.exit, C["green_light"])):
                for x, y in tiles:
                    pygame.draw.rect(self.screen, col, (ox + x * tile_size + 3, oy + y * tile_size + 3,
                                                        tile_size - 6, tile_size - 6), 3)

        # Selected unit's tile
        if self.selected_unit and shown in (Phase.SELECTED, Phase.MOVED, Phase.FORECAST):
            u = self.selected_unit
            pygame.draw.rect(self.screen, C["white"],
                             (ox + u.x * tile_size + 2, oy + u.y * tile_size + 2, tile_size - 4, tile_size - 4), 2)

        # Cursor (dark under-stroke keeps it visible on any tile/highlight)
        if self.map.in_bounds(*self.cursor_pos):
            x, y = self.cursor_pos
            rect = pygame.Rect(ox + x * tile_size, oy + y * tile_size, tile_size, tile_size)
            pygame.draw.rect(self.screen, C["black"], rect, 5)
            pygame.draw.rect(self.screen, C["cursor"], rect.inflate(-2, -2), 3)

    def _draw_units(self) -> None:
        """Draw unit sprites with an HP bar and name label inside their own tile"""
        if not self.map:
            return

        from ui_constants import _map_origin, TEAM_COLOR
        from ui_panel import fit_text, hp_color

        tile_size, ox, oy = self._view()

        # Each tile is split into sprite (top) / HP bar / name strip
        # (bottom). Keeping the label inside the unit's own tile, clipped
        # to the tile width, is what stops neighbouring names overlapping.
        show_names = tile_size >= 56
        label_h = 15 if show_names else 0
        bar_h = max(3, tile_size // 22)
        sprite_box = tile_size - label_h - bar_h - 3
        name_size = 13 if tile_size >= 90 else 11

        strips = self.__dict__.setdefault("_label_strips", {})
        if tile_size not in strips:
            strip = pygame.Surface((tile_size - 2, max(1, label_h)), pygame.SRCALPHA)
            strip.fill((10, 10, 20, 190))
            strips[tile_size] = strip

        # A unit that dies in the current fight stays on the map (with the HP
        # the combat window is showing) until the window closes.
        anim = self.combat_animator if self.phase == Phase.COMBAT_ANIM else None
        fighters = {id(anim.atk): ("atk", anim), id(anim.dfd): ("dfd", anim)} if anim else {}

        seen = self.flow.battle.visible() if (self.flow and self.flow.battle) else None
        for unit in sorted(self._units(), key=lambda u: u.uid in self._visual_pos):
            if seen is not None and unit.team in ("enemy", "neutral") and (unit.x, unit.y) not in seen:
                continue
            if not unit.is_alive and id(unit) not in fighters:
                continue

            walking = unit.uid in self._visual_pos
            vx, vy = self._visual_pos[unit.uid] if walking else (unit.x, unit.y)
            px, py = int(ox + vx * tile_size), int(oy + vy * tile_size)
            team_col = TEAM_COLOR.get(unit.team, C["white"])

            # The class's map sprite fills its tile on the same 32 px grid
            # (feet on art row 29, so the HP bar fits under them). Walking
            # units face their step; standing units face the viewer and
            # blink now and then.
            if map_units.class_key(unit.unit_class):
                if walking:
                    anim, frame = "walk", (self._walk_tick // 5) % 4
                    facing = self.__dict__.get("_facing", {}).get(unit.uid, "down")
                else:
                    anim, facing = "idle", "down"
                    frame = int((pygame.time.get_ticks() + 977 * hash(unit.uid)) % 4200 < 140)
                sprite = self.sprite_cache.unit(unit, anim=anim, frame=frame, tile_size=tile_size,
                                                facing=facing)
                if sprite:
                    self.screen.blit(sprite, (px, py))
            else:
                # Old reference-sheet sprites: SpriteCache.unit() subtracts a
                # 4px margin from tile_size itself.
                frame = (self._walk_tick // 5) % 4 if walking else 0
                bob = int(abs(((self._walk_tick // 3) % 4) - 1.5) * 2) - 3 if walking else 0
                sprite = self.sprite_cache.unit(unit, anim="walk", frame=frame, tile_size=sprite_box + 4)
                if sprite:
                    self.screen.blit(sprite, (px + (tile_size - sprite.get_width()) // 2, py + 1 + bob))

            # HP bar: under the feet of a grid sprite, under the old sprite box otherwise
            grid = map_units.class_key(unit.unit_class) is not None
            bar = pygame.Rect(px + 4, py + tile_size - bar_h - 1 if grid else py + sprite_box + 2, tile_size - 8, bar_h)
            shown_hp = unit.hp
            if id(unit) in fighters:
                which, a = fighters[id(unit)]
                shown_hp = a.atk_hp_disp if which == "atk" else a.dfd_hp_disp
            pct = max(0.0, min(1.0, shown_hp / max(unit.max_hp, 1)))
            pygame.draw.rect(self.screen, C["black"], bar.inflate(2, 2))
            pygame.draw.rect(self.screen, hp_color(pct), (bar.x, bar.y, int(bar.w * pct), bar.h))

            # Name strip (dimmed once a player unit has finished its turn). Over a
            # grid sprite it would hide the legs: there only for the unit under
            # the cursor or the selected one, drawn just below its tile.
            focus = (unit.x, unit.y) == tuple(self.cursor_pos) or unit is self.selected_unit
            if show_names and (not grid or focus):
                ly = py + tile_size + 1 if grid else py + tile_size - label_h - 1
                self.screen.blit(strips[tile_size], (px + 1, ly))
                done = unit.team == "player" and getattr(unit, "attacked", False)
                name = fit_text(self.fsm, unit.name, tile_size - 8, name_size)
                rect = self.fsm.get_rect(name, size=name_size)
                self.fsm.render_to(
                    self.screen,
                    (px + (tile_size - rect.width) // 2, ly + (label_h - name_size) // 2 + 1),
                    name, fgcolor=C["dim"] if done else team_col, size=name_size,
                )

        # Floating "+HP" text that rises from the healed unit's tile
        for pop in self._popups:
            tx = ox + pop["pos"][0] * tile_size + tile_size // 2
            ty = oy + pop["pos"][1] * tile_size + tile_size // 3 - pop["t"] // 2
            size = max(18, tile_size // 4)
            r = self.flg.get_rect(pop["text"], size=size)
            self.flg.render_to(self.screen, (tx - r.width // 2 + 1, ty + 1), pop["text"], fgcolor=C["black"], size=size)
            self.flg.render_to(self.screen, (tx - r.width // 2, ty), pop["text"], fgcolor=pop["color"], size=size)
        self.screen.set_clip(None)

    def run(self) -> None:
        """Main game loop"""
        # FIXED — this used to unconditionally call self.start_chapter(1)
        # here, which is original-project code that predates the title
        # screen, difficulty-select, and cutscene work done later: it
        # skipped Phase.TITLE (set by __init__) and jumped straight into
        # Chapter 1 (and its intro cutscene) on every single launch, no
        # matter what title/difficulty-select flow existed. That's why
        # confirming or pressing anything at what looked like "the game"
        # had no visible effect -- the player was actually already three
        # phases past the title screen, inside a cutscene, before the
        # window even finished its first frame. __init__ already sets
        # self.phase = Phase.TITLE; the loop just needs to start naturally
        # from there and let the player's own input drive start_chapter().
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                else:
                    self.handle_input(event)
            
            self.update()
            self.draw()
            pygame.display.flip()
            self.clock.tick(60)
        
        pygame.quit()


if __name__ == "__main__":
    game = TacticsGame()
    game.run()
