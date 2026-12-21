"""
tactics_mode.py — Main game loop, state machine, and system integration.
"""
from __future__ import annotations
import pygame
import pygame.freetype
from typing import Optional

from ui_constants import Phase, _tile, GameConfig, DEFAULT_KEYS, C
from ui_panel import SpriteCache
from ui_combat_animator import CombatAnimator
from ui_logger import _ilog
from ui_sfx import SFX, ChiptuneEngine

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
import shop

# Order shown on the difficulty-select screen (see Phase.SETTINGS handling
# below). Index 1 (NORMAL) is the default cursor position.
_DIFFICULTY_CHOICES = [GameDifficulty.EASY, GameDifficulty.NORMAL, GameDifficulty.HARD, GameDifficulty.LUNATIC]
_DIFFICULTY_BLURBS = {
    GameDifficulty.EASY: "Relaxed pacing. Focus on story.",
    GameDifficulty.NORMAL: "Balanced challenge. Recommended.",
    GameDifficulty.HARD: "Challenging. Limited resources.",
    GameDifficulty.LUNATIC: "Extreme difficulty. Masters only.",
}
from level_scaling import get_scaled_enemy, get_scaled_boss
from maps import get_chapter_enemies
from unit_factory import build_player_units, get_starting_weapon
import items
import enemy_ai

from character_portrait import PortraitType, PortraitEmotion, get_portrait_manager
from character_portrait_registry import register_all_portraits
from character_profile_panel import CharacterProfilePanel, CharacterDetailsPanelSmall
from cutscene_system import CutscenePlayer, get_cutscene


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
        
        # Fonts
        self.fsm = pygame.freetype.Font(None, 14)
        self.fmd = pygame.freetype.Font(None, 18)
        self.flg = pygame.freetype.Font(None, 24)
        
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
        self._levelup_messages: list[str] = []
        self._inv_cursor: int = 0
        self._inv_message: str = ""
        self._status_message: str = ""
        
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
        return "Game saved." if ok else "Save failed — see console for details."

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
        return f"Loaded — Chapter {self.chapter}."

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
            self.cutscene_player.load_cutscene(cutscene)
            self.phase = Phase.CUTSCENE
        else:
            self.phase = Phase.IDLE

        print(f"[Game] Started chapter {chapter_id} "
              f"({len(self.player_units)} player units, {len(self.enemy_units)} enemies, "
              f"difficulty={self.difficulty.value})")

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
            self._status_message = "No target there"
            return
        skill, reason = skill_combat.can_use_skill(self.selected_unit)
        if skill is None:
            self._status_message = reason
            return
        result = skill_combat.use_skill(self.selected_unit, target, skill, chapter=self.chapter)
        self._status_message = result["log"][-1] if result["log"] else ""
        self.selected_unit.attacked = True
        SFX.play("confirm" if result["success"] else "cancel")

    def _get_terrain_at(self, x: int, y: int) -> tuple[int, int]:
        """Get terrain def/avoid bonuses"""
        ter = self.map.ter(x, y)
        return (ter.def_bonus, ter.avo_bonus) if ter else (0, 0)

    def _select_unit_at_cursor(self) -> None:
        """Select unit at cursor position"""
        unit = self._find_unit_at(*self.cursor_pos, self.player_units)
        if not unit or not unit.is_alive:
            return
        
        self.selected_unit = unit
        self.phase = Phase.SELECTED
        
        all_units = self.player_units + self.enemy_units
        self.movement_tiles = self.map.reachable(unit, all_units)
        self.attack_tiles = self.map.attack_range_from(self.movement_tiles, 1, 3)
        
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
        """Move selected unit to cursor"""
        if self.phase != Phase.SELECTED or not self.selected_unit:
            return
        if self.cursor_pos not in self.movement_tiles:
            return
        
        self.selected_unit.x, self.selected_unit.y = self.cursor_pos
        self.selected_unit.moved = True
        self.phase = Phase.MOVED
        
        _ilog("unit_moved", f"{self.selected_unit.name} to {self.cursor_pos}", phase=self.phase)
        SFX.play("confirm")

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
        
        target = self._find_unit_at(*self.cursor_pos, self.enemy_units)
        if not target:
            return
        
        ter_def, ter_avo = self._get_terrain_at(*target.x, target.y)
        atk_supporters = self._adjacent_supporters(self.selected_unit, self.player_units)
        def_supporters = self._adjacent_supporters(target, self.enemy_units)
        fc = build_forecast(self.selected_unit, target, ter_def, ter_avo,
                             weather_effect=self.current_weather.as_combat_dict(),
                             attacker_supporters=atk_supporters,
                             defender_supporters=def_supporters)

        self._pending_forecast = fc
        self._pending_target = target
        self._pending_terrain = (ter_def, ter_avo)
        self._pending_supporters = (atk_supporters, def_supporters)
        self._pending_matchup_label = self._describe_matchup(self.selected_unit, target)
        self.phase = Phase.FORECAST
        SFX.play("confirm")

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
        """Resolve the attack the player already previewed in Phase.FORECAST,
        using the exact same forecast/terrain/supporters that were shown --
        the preview and the real roll must agree (see combat.py's
        resolve_combat() fix for why that wasn't always true before)."""
        if self.phase != Phase.FORECAST or not self.selected_unit or not self._pending_target:
            return

        target = self._pending_target
        fc = self._pending_forecast
        ter_def, ter_avo = self._pending_terrain
        atk_supporters, def_supporters = self._pending_supporters

        self.combat_animator = CombatAnimator(
            self.selected_unit, target, fc, self.assets, self.fmd, self.flg
        )
        self.phase = Phase.COMBAT_ANIM
        
        self.selected_unit.attacked = True
        # FIXED — apply_exp()'s return value (unit.gain_exp()'s level-up
        # messages, e.g. stat gains on level-up) used to be discarded by
        # calling this as a bare statement. Phase.LEVEL_UP existed in the
        # enum and was never entered either; rather than build a whole
        # separate modal phase for this, the messages are shown as a
        # banner on the normal map view (see draw()'s map-phase branch)
        # until the next unit is selected or another attack happens.
        self._levelup_messages = apply_exp(self.selected_unit, resolve_combat(
            self.selected_unit, target, ter_def, ter_avo, self.chapter,
            weather_effect=self.current_weather.as_combat_dict(),
            attacker_supporters=atk_supporters,
            defender_supporters=def_supporters,
        )["exp_attacker"])
        
        emotion = PortraitEmotion.HAPPY if target.is_alive else PortraitEmotion.SAD
        self.portrait_manager.set_emotion(self.selected_unit.uid, emotion)
        
        _ilog("combat_resolved", f"{self.selected_unit.name} vs {target.name}", phase=self.phase)
        SFX.play("attack")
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
                if next_chapter <= 5:
                    self.start_chapter(next_chapter)
                else:
                    self.phase = Phase.TITLE  # no chapter 6 -- campaign complete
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
        self.turn += 1
        self.phase = Phase.ENEMY
        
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
        self.portrait_manager.clear_all()
        SFX.play("cancel")

    def _move_cursor(self, direction: str) -> None:
        """Move cursor"""
        dx, dy = CURSOR_MOVES[direction]
        self.cursor_pos = (self.cursor_pos[0] + dx, self.cursor_pos[1] + dy)

    def handle_input(self, event: pygame.event.Event) -> None:
        """Handle user input"""
        if event.type != pygame.KEYDOWN:
            return
        
        key = event.key
        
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
        if self.phase == Phase.TITLE:
            if key in DEFAULT_KEYS["confirm"]:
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
                self._end_turn()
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
                self.phase = Phase.SELECTED if self.selected_unit.moved else Phase.IDLE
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
                self.selected_unit = None
                self.movement_tiles.clear()
                self.attack_tiles.clear()
                self.phase = self._check_battle_end() or Phase.IDLE
        elif self.phase == Phase.CUTSCENE:
            self.cutscene_player.update()
            if self.cutscene_player.done:
                self.phase = Phase.IDLE
                self.portrait_manager.clear_all()
        elif self.phase == Phase.ENEMY:
            # FIXED — this phase was set by _end_turn() but never handled
            # anywhere: nothing transitioned out of it, and nothing in the
            # whole codebase ever called enemy_ai.py's decision functions
            # at all. The game would freeze here indefinitely after the
            # first player turn ended, regardless of how much AI logic
            # existed in enemy_ai.py. Runs every living enemy's full turn
            # (assess -> decide -> move/attack, via
            # enemy_ai.run_enemy_phase(), built alongside this fix) in one
            # synchronous batch rather than animating each individually —
            # see execute_enemy_turn()'s docstring for why that's a
            # deliberate, flagged simplification and not a hidden gap.
            log = enemy_ai.run_enemy_phase(self.enemy_units, self.enemy_ais, self.player_units, self.map, self.chapter,
                                            weather_effect=self.current_weather.as_combat_dict())
            for line in log:
                _ilog("enemy_turn", line)
            for unit in self.enemy_units:
                unit.moved = unit.attacked = False
            self.selected_unit = None
            self.phase = self._check_battle_end() or Phase.IDLE
        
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
        if self.player_units and all(not u.is_alive for u in self.player_units):
            _ilog("battle_defeat", f"Chapter {self.chapter} failed", phase=Phase.DEFEAT)
            return Phase.DEFEAT
        if self.map and self.map.check_objectives(self.player_units, self.enemy_units):
            _ilog("battle_victory", f"Chapter {self.chapter} cleared", phase=Phase.VICTORY)
            return Phase.VICTORY
        return None

    def _draw_base_camp(self) -> None:
        """Minimal text-list rendering, matching the difficulty-select and
        forecast screens: no dedicated art, just enough for the hub to be
        usable. A future pass can reskin this with real panel art."""
        title, _ = self.flg.render("Base Camp", fgcolor=C["gold"])
        self.screen.blit(title, (40, 30))

        if self._camp_mode == "dialogue":
            header, _ = self.fmd.render(self._camp_dialogue_header, fgcolor=C["gold"])
            self.screen.blit(header, (40, 80))
            if self._camp_dialogue_index < len(self._camp_dialogue_lines):
                line = self._camp_dialogue_lines[self._camp_dialogue_index]
                text, _ = self.fmd.render(line, fgcolor=C["white"])
                self.screen.blit(text, (40, 130))
            hint, _ = self.fmd.render("Confirm to continue", fgcolor=C["dim"])
            self.screen.blit(hint, (40, 500))
            return

        if self._camp_mode == "roster":
            roster = self._camp_roster()
            gold_text, _ = self.fmd.render(f"Gold: {self.gold}", fgcolor=C["gold"])
            self.screen.blit(gold_text, (self.screen.get_width() - 160, 30))
            hint, _ = self.fmd.render(
                "Confirm: manage unit — Save — End Turn: leave camp, start next chapter", fgcolor=C["dim"]
            )
            self.screen.blit(hint, (40, 500))
            for i, unit in enumerate(roster):
                color = C["gold"] if i == self._camp_roster_cursor else C["white"]
                label = f"{'> ' if i == self._camp_roster_cursor else '  '}{unit.name}  Lv{unit.level}  {unit.unit_class}"
                text, _ = self.fmd.render(label, fgcolor=color)
                self.screen.blit(text, (40, 80 + i * 26))
            return

        # self._camp_mode == "unit"
        unit = self._camp_unit
        tabs = ["Promote", "Equip", "Bonds", "Shop"]
        x = 40
        for i, name in enumerate(tabs):
            color = C["gold"] if i == self._camp_tab else C["dim"]
            text, _ = self.fmd.render(f"[{name}]", fgcolor=color)
            self.screen.blit(text, (x, 80))
            x += 110
        uname, _ = self.fmd.render(f"{unit.name} — Lv{unit.level} {unit.unit_class}", fgcolor=C["white"])
        self.screen.blit(uname, (40, 110))
        gold_text, _ = self.fmd.render(f"Gold: {self.gold}", fgcolor=C["gold"])
        self.screen.blit(gold_text, (self.screen.get_width() - 160, 80))

        if self._camp_tab == 0:
            options = base_camp.list_promotion_options(unit)
            for i, opt in enumerate(options):
                color = C["gold"] if i == self._camp_option_cursor else (C["white"] if opt.eligible else C["dim"])
                label = f"{'> ' if i == self._camp_option_cursor else '  '}{opt.class_name}"
                if not opt.eligible:
                    label += f" ({opt.reason})"
                text, _ = self.fmd.render(label, fgcolor=color)
                self.screen.blit(text, (40, 150 + i * 26))
        elif self._camp_tab == 1:
            options = base_camp.list_equippable(unit)
            for i, (index, item) in enumerate(options):
                equipped = index == unit.equipped
                color = C["gold"] if i == self._camp_option_cursor else C["white"]
                label = f"{'> ' if i == self._camp_option_cursor else '  '}{item.get('name')}"
                if equipped:
                    label += " (equipped)"
                text, _ = self.fmd.render(label, fgcolor=color)
                self.screen.blit(text, (40, 150 + i * 26))
        elif self._camp_tab == 2:
            options = base_camp.list_bond_partners(unit, self._camp_roster())
            for i, (ally, achieved, has_more) in enumerate(options):
                color = C["gold"] if i == self._camp_option_cursor else C["white"]
                rank_label = base_camp.RANK_LETTERS.get(achieved, "—")
                status = "New scene available!" if has_more else "Maxed"
                label = f"{'> ' if i == self._camp_option_cursor else '  '}{ally.name}  Rank {rank_label}  ({status})"
                text, _ = self.fmd.render(label, fgcolor=color)
                self.screen.blit(text, (40, 150 + i * 26))
        else:
            # FIXED — see handle_input()'s Phase.BASE_CAMP Shop-tab comment.
            options = shop.list_shop_items(self.chapter)
            for i, item in enumerate(options):
                affordable = self.gold >= item.cost
                color = C["gold"] if i == self._camp_option_cursor else (C["white"] if affordable else C["dim"])
                label = f"{'> ' if i == self._camp_option_cursor else '  '}{item.name} — {item.cost}g"
                text, _ = self.fmd.render(label, fgcolor=color)
                self.screen.blit(text, (40, 150 + i * 26))

        if self._camp_message:
            msg, _ = self.fmd.render(self._camp_message, fgcolor=C["gold"])
            self.screen.blit(msg, (40, 460))
        hint, _ = self.fmd.render("Left/Right: tab — Confirm: select — Cancel: back", fgcolor=C["dim"])
        self.screen.blit(hint, (40, 500))

    def draw(self) -> None:
        """Render game"""
        self.screen.fill(C["bg"])
        
        if self.phase == Phase.TITLE:
            # FIXED — was self.flg.render("...", True, C["gold"]) then a
            # direct .blit(text, ...): that's standard pygame.font.Font's
            # calling convention (text, antialias, color) -> Surface, but
            # self.flg is a pygame.freetype.Font (see __init__'s note on
            # why) whose render() takes (text, fgcolor, bgcolor, ...) and
            # returns a (Surface, Rect) tuple, not a bare Surface. Both
            # the call and the unpacking needed correcting.
            text, _ = self.flg.render("Tactics: Fire & Wind", fgcolor=C["gold"])
            self.screen.blit(text, (400, 400))
            text2, _ = self.fmd.render("Press confirm to begin", fgcolor=C["white"])
            self.screen.blit(text2, (400, 440))
            if self._status_message:
                msg, _ = self.fmd.render(self._status_message, fgcolor=C["gold"])
                self.screen.blit(msg, (400, 470))
            hint3, _ = self.fmd.render("Load: continue a saved game", fgcolor=C["dim"])
            self.screen.blit(hint3, (400, 500))
        elif self.phase == Phase.SETTINGS:
            # Difficulty-select screen — see Phase.TITLE/Phase.SETTINGS
            # input handling for why this exists. Minimal text list,
            # same rendering style as the title/victory/defeat screens
            # above, not a full menu widget.
            title, _ = self.flg.render("Select Difficulty", fgcolor=C["gold"])
            self.screen.blit(title, (400, 300))
            for i, choice in enumerate(_DIFFICULTY_CHOICES):
                color = C["gold"] if i == self._difficulty_cursor else C["white"]
                label = f"{'> ' if i == self._difficulty_cursor else '  '}{choice.value.capitalize()}"
                text, _ = self.fmd.render(label, fgcolor=color)
                self.screen.blit(text, (400, 350 + i * 30))
            blurb, _ = self.fmd.render(
                _DIFFICULTY_BLURBS[_DIFFICULTY_CHOICES[self._difficulty_cursor]], fgcolor=C["white"]
            )
            self.screen.blit(blurb, (400, 350 + len(_DIFFICULTY_CHOICES) * 30 + 20))
        elif self.phase == Phase.VICTORY:
            # FIXED — see _check_battle_end()'s docstring. Kept minimal
            # (message + confirm-to-continue) rather than a full
            # results/rewards screen, same scoping precedent as the
            # Phase.TITLE fix: that's real, separate UI work.
            text, _ = self.flg.render(f"Chapter {self.chapter} Complete!", fgcolor=C["gold"])
            self.screen.blit(text, (400, 380))
            text2, _ = self.fmd.render("Press confirm to continue", fgcolor=C["white"])
            self.screen.blit(text2, (400, 420))
        elif self.phase == Phase.DEFEAT:
            text, _ = self.flg.render("Defeat...", fgcolor=C["gold"])
            self.screen.blit(text, (400, 380))
            text2, _ = self.fmd.render("Press confirm to return to title", fgcolor=C["white"])
            self.screen.blit(text2, (400, 420))
        elif self.phase in (Phase.IDLE, Phase.SELECTED, Phase.MOVED):
            self._draw_map()
            self._draw_units()
            if self.selected_unit:
                self.details_panel.draw(self.selected_unit, self.screen)
            if self.current_weather.weather_type != weather_system.WeatherType.CLEAR:
                # New: weather.py. Only shown when it's not Clear, so the
                # common case doesn't clutter the HUD with a no-op label.
                w_text, _ = self.fmd.render(
                    f"Weather: {self.current_weather.display_name}", fgcolor=C["white"]
                )
                self.screen.blit(w_text, (self.screen.get_width() - 220, 10))
            if self._levelup_messages:
                # FIXED — apply_exp()'s level-up messages used to be
                # discarded outright; see _confirm_forecast()'s comment.
                for i, msg in enumerate(self._levelup_messages):
                    text, _ = self.fmd.render(msg, fgcolor=C["gold"])
                    self.screen.blit(text, (40, 40 + i * 24))
            if self._status_message:
                text, _ = self.fmd.render(self._status_message, fgcolor=C["gold"])
                self.screen.blit(text, (40, 460))
            self.portrait_manager.draw(self.screen)
        elif self.phase == Phase.COMBAT_ANIM:
            self._draw_map()
            self._draw_units()
            self.portrait_manager.draw(self.screen)
            self.combat_animator.draw(self.screen, self.fsm)
        elif self.phase == Phase.FORECAST:
            # FIXED — Phase.FORECAST existed in the Phase enum but was
            # never entered or drawn; see _execute_combat()'s docstring.
            # Minimal text readout, same rendering style as the other
            # text-only screens in this method, not a full animated panel.
            self._draw_map()
            self._draw_units()
            target = self._pending_target
            fc = self._pending_forecast or {}
            if target and fc:
                lines = [
                    f"{self.selected_unit.name}  vs  {target.name}",
                    self._pending_matchup_label,
                    f"Hit: {fc.get('hit', 0)}%   Dmg: {fc.get('dmg', 0)}   Crit: {fc.get('crit', 0)}%",
                ]
                counter = fc.get("counter") or {}
                if fc.get("can_counter") and counter:
                    lines.append(
                        f"Counter — Hit: {counter.get('hit', 0)}%   "
                        f"Dmg: {counter.get('dmg', 0)}   Crit: {counter.get('crit', 0)}%"
                    )
                atk_sup, def_sup = self._pending_supporters
                if atk_sup or def_sup:
                    lines.append(
                        f"Support bonus active ({len(atk_sup)} attacker / {len(def_sup)} defender ally)"
                    )
                lines.append("Confirm to attack — Cancel to back out")
                for i, line in enumerate(lines):
                    color = C["gold"] if i == 0 else C["white"]
                    text, _ = self.fmd.render(line, fgcolor=color)
                    self.screen.blit(text, (40, 40 + i * 26))
        elif self.phase == Phase.BASE_CAMP:
            self._draw_base_camp()
        elif self.phase == Phase.INVENTORY:
            # FIXED — see handle_input()'s Phase.INVENTORY comment for why
            # this screen (and items.use_item()) didn't exist before.
            self._draw_map()
            self._draw_units()
            unit = self.selected_unit
            title, _ = self.fmd.render(f"{unit.name}'s Items", fgcolor=C["gold"])
            self.screen.blit(title, (40, 40))
            usable = [(i, it) for i, it in enumerate(unit.inventory) if it.get("effect")]
            if not usable:
                text, _ = self.fmd.render("No usable items", fgcolor=C["dim"])
                self.screen.blit(text, (40, 80))
            for i, (_index, item) in enumerate(usable):
                color = C["gold"] if i == self._inv_cursor else C["white"]
                label = f"{'> ' if i == self._inv_cursor else '  '}{item.get('name')}"
                text, _ = self.fmd.render(label, fgcolor=color)
                self.screen.blit(text, (40, 80 + i * 26))
            if self._inv_message:
                msg, _ = self.fmd.render(self._inv_message, fgcolor=C["gold"])
                self.screen.blit(msg, (40, 300))
            hint, _ = self.fmd.render("Confirm: use — Cancel: back", fgcolor=C["dim"])
            self.screen.blit(hint, (40, 340))
        elif self.phase == Phase.STAT:
            if self.selected_unit:
                self.profile_panel.draw(self.selected_unit, self.screen)
        elif self.phase == Phase.CUTSCENE:
            self.cutscene_player.draw(self.screen)

    def _draw_map(self) -> None:
        """Draw map tiles"""
        if not self.map:
            return
        
        tile_size = _tile(self.screen, self.map.width, self.map.height)
        
        for y in range(self.map.height):
            for x in range(self.map.width):
                color = TERRAIN_COLORS.get(self.map.grid[y][x], (100, 100, 100))
                rect = (x * tile_size, y * tile_size, tile_size, tile_size)
                pygame.draw.rect(self.screen, color, rect)
                pygame.draw.rect(self.screen, C["panel_border"], rect, 1)
        
        # Range highlights
        if self.phase == Phase.SELECTED:
            for x, y in self.movement_tiles:
                rect = (x * tile_size + 2, y * tile_size + 2, tile_size - 4, tile_size - 4)
                pygame.draw.rect(self.screen, C["move_hl"], rect, 1)
        elif self.phase == Phase.MOVED:
            for x, y in self.attack_tiles:
                if (x, y) not in self.movement_tiles:
                    rect = (x * tile_size + 4, y * tile_size + 4, tile_size - 8, tile_size - 8)
                    pygame.draw.rect(self.screen, C["atk_hl"], rect, 1)
        
        # Cursor
        if self.map.in_bounds(*self.cursor_pos):
            x, y = self.cursor_pos
            rect = (x * tile_size, y * tile_size, tile_size, tile_size)
            pygame.draw.rect(self.screen, C["cursor"], rect, 2)

    def _draw_units(self) -> None:
        """Draw unit sprites"""
        if not self.map:
            return
        
        tile_size = _tile(self.screen, self.map.width, self.map.height)
        
        for unit in self.player_units + self.enemy_units:
            if not unit.is_alive:
                continue
            
            sprite = self.sprite_cache.unit(unit, tile_size=tile_size)
            if sprite:
                x = unit.x * tile_size + (tile_size - sprite.get_width()) // 2
                y = unit.y * tile_size + (tile_size - sprite.get_height()) // 2
                self.screen.blit(sprite, (x, y))
            
            # FIXED — same freetype render()/blit() mismatch as the
            # TITLE-phase text above.
            text, _ = self.fmd.render(unit.name, fgcolor=C["white"])
            self.screen.blit(text, (unit.x * tile_size, unit.y * tile_size - 20))

    def run(self) -> None:
        """Main game loop"""
        self.start_chapter(1)
        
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
