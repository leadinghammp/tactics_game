"""
DEPRECATED — superseded by tactics_mode.py.

Kept for reference only, not part of the active source tree. This variant
has the same CharacterProfilePanel/portrait feature set as the canonical
tactics_mode.py, but still carries dead imports (`Panel`, `StatPanel`,
`InventoryPanel`, `Difficulty`, `ILOG`, and the broken
`core.unit_classes.CLASSES`) that the audit removed, and duplicates logic
the canonical version extracted into helper methods. See
TACTICS_MODE_AUDIT.md for the audit that produced the canonical version.

tactics_mode.py — Main game loop, state machine, phase handling, 
and integration of all game systems (combat, UI, persistence, terrain, portraits).
"""
from __future__ import annotations
import pygame
from dataclasses import dataclass
from typing import Optional

from ui_constants import Phase, _tile, GameConfig, DEFAULT_KEYS, C, Difficulty
from ui_panel import Panel, SpriteCache, StatPanel, InventoryPanel
from ui_combat_animator import CombatAnimator
from ui_logger import ILOG, _ilog
from ui_sfx import SFX, ChiptuneEngine

# FIXED: map_engine/units/combat were still importing the dead `core.*`
# package — same root cause as Item #7b / Gap #10 elsewhere in the codebase.
# Renamed to match the established core.X -> X_updated convention.
from map_engine import ChapterMap, build_chapter, TERRAIN
from units import Unit
from combat import build_forecast, resolve_combat, apply_exp
# KNOWN ISSUE — deliberately NOT fixed: `core.unit_classes.CLASSES` has no
# replacement anywhere in the codebase (same missing-data problem as
# units.py's CLASS_GROWTHS crash). Inventing class_tree-backed data
# would fabricate design content. See GAME_DESIGN_DECISIONS.md "Known Data &
# Balance Issues". Needs class_tree.py before this can be resolved for real.
from core.unit_classes import CLASSES
from save_state import SaveState

from character_portrait import PortraitManager, PortraitType, PortraitEmotion
from character_portrait import get_portrait_manager
from character_portrait_registry import register_all_portraits
from character_profile_panel import CharacterProfilePanel, CharacterDetailsPanelSmall
from cutscene_system import CutscenePlayer


@dataclass
class GameState:
    """Complete game state snapshot"""
    phase: Phase
    chapter: int
    turn: int
    cursor_pos: tuple[int, int]
    selected_unit: Optional[Unit] = None
    selected_pos: Optional[tuple[int, int]] = None
    movement_tiles: set[tuple[int, int]] = None
    attack_tiles: set[tuple[int, int]] = None


class TacticsGame:
    """
    Main game engine: coordinate systems, phase management, game loop.
    Integrates combat, UI, persistence, terrain, and portrait systems.
    """
    
    def __init__(self, screen_w: int = 1440, screen_h: int = 900):
        """Initialize game engine"""
        global SFX  # FIXED — must be declared before SFX is referenced
        # anywhere in this method (it was used ~20 lines below its
        # reassignment before, which is a real SyntaxError).
        pygame.init()
        
        self.screen = pygame.display.set_mode((screen_w, screen_h))
        pygame.display.set_caption("Tactics: Fire & Wind")
        self.clock = pygame.time.Clock()
        self.running = True
        
        # Fonts
        self.fsm = pygame.font.Font(None, 14)
        self.fmd = pygame.font.Font(None, 18)
        self.flg = pygame.font.Font(None, 24)
        
        # Assets
        from assets import AssetRegistry
        self.assets = AssetRegistry()
        self.sprite_cache = SpriteCache(self.assets)
        
        # Portraits & Cutscenes
        self.portrait_manager = get_portrait_manager(self.assets)
        register_all_portraits(self.portrait_manager)
        self.cutscene_player = CutscenePlayer(self.portrait_manager, SFX, None)
        
        # Game state
        self.phase = Phase.TITLE
        self.chapter = 1
        self.turn = 1
        self.map: Optional[ChapterMap] = None
        self.player_units: list[Unit] = []
        self.enemy_units: list[Unit] = []
        
        self.cursor_pos = (0, 0)
        self.selected_unit: Optional[Unit] = None
        self.selected_pos: Optional[tuple[int, int]] = None
        self.movement_tiles: set[tuple] = set()
        self.attack_tiles: set[tuple] = set()
        
        # Key state
        self.keys_down = set()
        self.key_repeat = {}
        
        # UI Panels
        self.stat_panel = None
        self.inventory_panel = None
        self.profile_panel: Optional[CharacterProfilePanel] = None
        self.details_panel: Optional[CharacterDetailsPanelSmall] = None
        self.combat_animator: Optional[CombatAnimator] = None
        
        # Initialize profile panels
        profile_rect = pygame.Rect(200, 50, 1000, 800)
        self.profile_panel = CharacterProfilePanel(
            profile_rect, self.fsm, self.fmd, self.flg, self.portrait_manager
        )
        
        details_rect = pygame.Rect(10, 10, 250, 160)
        self.details_panel = CharacterDetailsPanelSmall(
            details_rect, self.fsm, self.fmd, self.flg, self.portrait_manager
        )
        
        # Persistence
        self.save_state = SaveState()
        
        # Audio
        SFX = ChiptuneEngine()  # global declared at top of __init__
        
        # Game configuration
        self.config = GameConfig()
        
        print("[Game] Initialized")

    def start_chapter(self, chapter_id: int) -> None:
        """Load and start a chapter"""
        print(f"[Game] Starting chapter {chapter_id}")
        
        self.chapter = chapter_id
        self.map = build_chapter(chapter_id)
        if not self.map:
            print(f"[Game] ERROR: Chapter {chapter_id} not found!")
            return
        
        # Initialize player units (from save or defaults)
        self.player_units = []
        self.enemy_units = []
        
        # Clear any portraits
        self.portrait_manager.clear_all()
        
        self.phase = Phase.IDLE
        self.turn = 1
        self.cursor_pos = (0, 0)
        self.selected_unit = None

    def _select_unit_at_cursor(self) -> None:
        """Select unit at cursor position"""
        for unit in self.player_units:
            if unit.x == self.cursor_pos[0] and unit.y == self.cursor_pos[1]:
                if unit.is_alive and not unit.is_done:
                    self.selected_unit = unit
                    self.phase = Phase.SELECTED
                    
                    # Calculate reachable and attack tiles
                    all_units = self.player_units + self.enemy_units
                    self.movement_tiles = self.map.reachable(unit, all_units)
                    self.attack_tiles = self.map.attack_range_from(
                        self.movement_tiles, 1, 3
                    )
                    
                    # Show portrait
                    self.portrait_manager.show_portrait(
                        unit.uid,
                        portrait_type=PortraitType.HALF_BODY,
                        emotion=PortraitEmotion.NEUTRAL,
                        position=(950, 200),
                    )
                    
                    _ilog("unit_selected", f"{unit.name} at ({unit.x}, {unit.y})", 
                          phase=self.phase, caller="select_unit_at_cursor")
                    SFX.play("select")
                    break

    def _deselect_unit(self) -> None:
        """Deselect current unit"""
        if self.selected_unit:
            _ilog("unit_deselected", f"{self.selected_unit.name}", 
                  phase=self.phase, caller="deselect_unit")
            self.portrait_manager.hide_portrait(self.selected_unit.uid)
            self.selected_unit = None
            self.movement_tiles.clear()
            self.attack_tiles.clear()
            self.phase = Phase.IDLE
            SFX.play("cancel")

    def _move_unit_to_cursor(self) -> None:
        """Move selected unit to cursor (if valid)"""
        if self.phase != Phase.SELECTED or not self.selected_unit:
            return
        
        if self.cursor_pos not in self.movement_tiles:
            return
        
        # Simple pathfinding (TODO: implement proper A* pathfinding)
        self.selected_unit.x = self.cursor_pos[0]
        self.selected_unit.y = self.cursor_pos[1]
        self.selected_unit.moved = True
        self.phase = Phase.MOVED
        _ilog("unit_moved", f"{self.selected_unit.name} to {self.cursor_pos}",
              phase=self.phase, caller="move_unit")
        SFX.play("confirm")

    def _show_forecast(self) -> None:
        """Show combat forecast for cursor target"""
        if self.phase != Phase.MOVED or not self.selected_unit:
            return
        
        # Find target at cursor
        target = None
        for unit in self.enemy_units:
            if unit.x == self.cursor_pos[0] and unit.y == self.cursor_pos[1]:
                target = unit
                break
        
        if not target:
            return
        
        # Get terrain
        ter = self.map.ter(target.x, target.y)
        terrain_def = ter.def_bonus if ter else 0
        terrain_avo = ter.avo_bonus if ter else 0
        
        # Build forecast
        fc = build_forecast(self.selected_unit, target, terrain_def, terrain_avo)
        
        # TODO: Display forecast panel
        _ilog("forecast_shown", f"{self.selected_unit.name} vs {target.name}",
              detail=f"Hit: {fc.get('hit', 0)}%, Dmg: {fc.get('dmg', 0)}",
              phase=self.phase, caller="show_forecast")

    def _execute_combat(self) -> None:
        """Execute combat between selected unit and cursor target"""
        if self.phase != Phase.MOVED or not self.selected_unit:
            return
        
        target = None
        for unit in self.enemy_units:
            if unit.x == self.cursor_pos[0] and unit.y == self.cursor_pos[1]:
                target = unit
                break
        
        if not target:
            return
        
        # Get terrain
        ter = self.map.ter(target.x, target.y)
        terrain_def = ter.def_bonus if ter else 0
        terrain_avo = ter.avo_bonus if ter else 0
        
        # Resolve combat
        result = resolve_combat(
            self.selected_unit, target,
            terrain_def, terrain_avo,
            self.chapter
        )
        
        # Show combat animation
        self.combat_animator = CombatAnimator(
            self.selected_unit, target,
            build_forecast(self.selected_unit, target, terrain_def, terrain_avo),
            self.assets, self.fmd, self.flg
        )
        self.phase = Phase.COMBAT_ANIM
        
        # Apply results
        self.selected_unit.attacked = True
        exp_messages = apply_exp(self.selected_unit, result["exp_attacker"])
        
        # Show attacker's portrait reaction
        emotion = PortraitEmotion.HAPPY if result["attacker_alive"] else PortraitEmotion.SAD
        self.portrait_manager.set_emotion(self.selected_unit.uid, emotion)
        
        _ilog("combat_resolved", f"{self.selected_unit.name} vs {target.name}",
              detail=f"Attacker alive: {result['attacker_alive']}, "
                     f"Defender alive: {result['defender_alive']}",
              phase=self.phase, caller="execute_combat")
        
        SFX.play("attack")

    def _end_turn(self) -> None:
        """End player phase and start enemy phase"""
        if self.phase not in (Phase.IDLE, Phase.MOVED):
            return
        
        # Reset unit state
        for unit in self.player_units:
            unit.moved = False
            unit.attacked = False
        
        # Hide all portraits
        self.portrait_manager.clear_all()
        
        self.turn += 1
        self.phase = Phase.ENEMY
        
        _ilog("turn_ended", f"Turn {self.turn}", phase=self.phase, caller="end_turn")
        SFX.play("end_turn")
        
        # TODO: Execute enemy AI turn

    def _show_character_profile(self, unit: Unit) -> None:
        """Show detailed character profile"""
        if not unit:
            return
        
        self.phase = Phase.STAT
        
        # Clear other portraits
        self.portrait_manager.clear_all()
        
        _ilog("profile_opened", f"{unit.name}", phase=self.phase, caller="show_profile")
        SFX.play("menu_confirm")

    def _close_character_profile(self) -> None:
        """Close character profile and return to map"""
        self.phase = Phase.IDLE
        self.portrait_manager.clear_all()
        SFX.play("cancel")

    def handle_input(self, event: pygame.event.Event) -> None:
        """Handle user input"""
        
        if event.type == pygame.KEYDOWN:
            self.keys_down.add(event.key)
            self.key_repeat[event.key] = 0
            
            # Phase-independent controls
            if event.key == DEFAULT_KEYS["settings"][0]:
                # TODO: Open settings menu
                pass
            
            # Phase-dependent controls
            if self.phase in (Phase.IDLE, Phase.SELECTED, Phase.MOVED):
                if event.key in DEFAULT_KEYS["up"]:
                    self.cursor_pos = (self.cursor_pos[0], self.cursor_pos[1] - 1)
                elif event.key in DEFAULT_KEYS["down"]:
                    self.cursor_pos = (self.cursor_pos[0], self.cursor_pos[1] + 1)
                elif event.key in DEFAULT_KEYS["left"]:
                    self.cursor_pos = (self.cursor_pos[0] - 1, self.cursor_pos[1])
                elif event.key in DEFAULT_KEYS["right"]:
                    self.cursor_pos = (self.cursor_pos[0] + 1, self.cursor_pos[1])
                
                elif event.key in DEFAULT_KEYS["confirm"]:
                    if self.phase == Phase.IDLE:
                        self._select_unit_at_cursor()
                    elif self.phase == Phase.SELECTED:
                        self._move_unit_to_cursor()
                    elif self.phase == Phase.MOVED:
                        self._execute_combat()
                
                elif event.key in DEFAULT_KEYS["cancel"]:
                    self._deselect_unit()
                
                elif event.key in DEFAULT_KEYS["end_turn"]:
                    self._end_turn()
                
                elif event.key in DEFAULT_KEYS["stat"]:
                    if self.selected_unit:
                        self._show_character_profile(self.selected_unit)
            
            # Profile panel controls
            elif self.phase == Phase.STAT:
                if event.key in DEFAULT_KEYS["cancel"]:
                    self._close_character_profile()
            
            # Cutscene controls
            elif self.phase == Phase.CUTSCENE:
                if event.key in DEFAULT_KEYS["confirm"]:
                    self.cutscene_player.advance()
                elif event.key in DEFAULT_KEYS["cancel"]:
                    self.cutscene_player.skip()
        
        elif event.type == pygame.KEYUP:
            self.keys_down.discard(event.key)
            self.key_repeat.pop(event.key, None)

    def update(self) -> None:
        """Update game state each frame"""
        
        # Combat animation
        if self.phase == Phase.COMBAT_ANIM and self.combat_animator:
            if self.combat_animator.done:
                self.phase = Phase.IDLE
                self.selected_unit = None
                self.movement_tiles.clear()
                self.attack_tiles.clear()
        
        # Cutscene playback
        if self.phase == Phase.CUTSCENE:
            self.cutscene_player.update()
            if self.cutscene_player.done:
                self.phase = Phase.IDLE
                self.portrait_manager.clear_all()
        
        # Portrait animations
        self.portrait_manager.update()

    def draw(self) -> None:
        """Render game state"""
        self.screen.fill(C["bg"])
        
        if self.phase == Phase.TITLE:
            self._draw_title()
        elif self.phase == Phase.IDLE or self.phase in (Phase.SELECTED, Phase.MOVED):
            self._draw_map()
            self._draw_units()
            self._draw_ui()
            self._draw_portraits()
        elif self.phase == Phase.COMBAT_ANIM:
            self._draw_map()
            self._draw_units()
            self._draw_portraits()
            self.combat_animator.draw(self.screen, self.fsm)
        elif self.phase == Phase.STAT:
            self._draw_profile_panel()
        elif self.phase == Phase.CUTSCENE:
            self.cutscene_player.draw(self.screen)

    def _draw_title(self) -> None:
        """Draw title screen"""
        # TODO: Implement title screen
        text = self.flg.render("Tactics: Fire & Wind", True, C["gold"])
        self.screen.blit(text, (400, 400))

    def _draw_map(self) -> None:
        """Draw map tiles"""
        if not self.map:
            return
        
        tile_size = _tile(self.screen, self.map.width, self.map.height)
        
        for y in range(self.map.height):
            for x in range(self.map.width):
                ter_key = self.map.grid[y][x]
                ter = self.map.ter(x, y)
                
                color = (100, 100, 100)  # Default gray
                if ter:
                    color = {
                        "grass": (100, 180, 60),
                        "forest": (60, 120, 40),
                        "water": (60, 120, 200),
                        "mountain": (140, 140, 140),
                        "fort": (180, 100, 100),
                        "wall": (100, 100, 100),
                    }.get(ter_key, (100, 100, 100))
                
                pygame.draw.rect(self.screen, color, (x * tile_size, y * tile_size, tile_size, tile_size))
                pygame.draw.rect(self.screen, C["panel_border"], (x * tile_size, y * tile_size, tile_size, tile_size), 1)
        
        # Draw movement range
        if self.phase == Phase.SELECTED and self.movement_tiles:
            for x, y in self.movement_tiles:
                pygame.draw.rect(self.screen, C["move_hl"], 
                               (x * tile_size + 2, y * tile_size + 2, tile_size - 4, tile_size - 4), 1)
        
        # Draw attack range
        if self.phase == Phase.MOVED and self.attack_tiles:
            for x, y in self.attack_tiles:
                if (x, y) not in self.movement_tiles:
                    pygame.draw.rect(self.screen, C["atk_hl"],
                                   (x * tile_size + 4, y * tile_size + 4, tile_size - 8, tile_size - 8), 1)
        
        # Draw cursor
        if self.map.in_bounds(self.cursor_pos[0], self.cursor_pos[1]):
            x, y = self.cursor_pos
            pygame.draw.rect(self.screen, C["cursor"],
                           (x * tile_size, y * tile_size, tile_size, tile_size), 2)

    def _draw_units(self) -> None:
        """Draw unit sprites on map"""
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
            
            # Draw unit name
            text = self.fmd.render(unit.name, True, C["white"])
            self.screen.blit(text, (unit.x * tile_size, unit.y * tile_size - 20))

    def _draw_ui(self) -> None:
        """Draw right-side UI panels"""
        
        # Details panel if unit selected
        if self.selected_unit:
            self.details_panel.draw(self.selected_unit, self.screen)

    def _draw_portraits(self) -> None:
        """Draw active character portraits"""
        self.portrait_manager.draw(self.screen)

    def _draw_profile_panel(self) -> None:
        """Draw full character profile"""
        if self.selected_unit:
            self.profile_panel.draw(self.selected_unit, self.screen)

    def run(self) -> None:
        """Main game loop"""
        self.start_chapter(1)
        
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                self.handle_input(event)
            
            self.update()
            self.draw()
            
            pygame.display.flip()
            self.clock.tick(60)
        
        pygame.quit()


if __name__ == "__main__":
    game = TacticsGame()
    game.run()
