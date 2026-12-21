"""
ui_constants.py — Game phases, color palette, key bindings, UI helpers, 
layout calculations, and game configuration.
"""
from __future__ import annotations
from enum import Enum, auto
import pygame


# ─── Screen Configuration ───

SW, SH = 1440, 900  # Screen width/height
TILE_BASE = 60      # Default tile size in pixels
FPS = 60            # Target frame rate
MAP_OFF_X_BASE = 310  # Default right panel width (wide enough for the pixel lettering)


def _zoom(s) -> float:
    """Calculate zoom factor based on window size"""
    return min(s.get_width() / SW, s.get_height() / SH)


def _panel_w(s) -> int:
    """Calculate right panel width (responsive)"""
    return max(150, int(MAP_OFF_X_BASE * _zoom(s)))


def _tile(screen, map_w: int = 20, map_h: int = 14) -> int:
    """
    Calculate tile display size so the full map fits within the available window area.
    
    Args:
        screen: Pygame surface
        map_w: Map width in tiles
        map_h: Map height in tiles
    
    Returns:
        Tile size in pixels
    """
    panel_w = _panel_w(screen)
    available_w = screen.get_width() - panel_w
    available_h = screen.get_height()
    tile_from_w = available_w // map_w
    tile_from_h = available_h // map_h
    return max(16, min(tile_from_w, tile_from_h))


def _map_origin(screen, map_w: int = 20, map_h: int = 14) -> tuple[int, int]:
    """
    Top-left pixel of the map so it sits centred in the area left of the
    right-hand panel column (the column is screen.get_width() - _panel_w()).
    Map cell (x, y) is drawn at origin + (x * tile, y * tile).
    """
    tile = _tile(screen, map_w, map_h)
    area_w = screen.get_width() - _panel_w(screen)
    return (max(0, (area_w - tile * map_w) // 2),
            max(0, (screen.get_height() - tile * map_h) // 2))


# ─── Color Palette ───

C = {
    # UI: colours from graphics/master_palette.json
    "bg": (34, 28, 51),
    "panel": (53, 55, 67),
    "panel_border": (64, 58, 76),
    "text": (244, 236, 223),
    "dim": (184, 177, 174),

    # Highlights
    "blue": (44, 107, 194),
    "blue_light": (132, 190, 232),
    "red": (195, 38, 73),
    "red_light": (232, 143, 120),
    "green": (78, 158, 114),
    "green_light": (150, 224, 160),

    # Special
    "cursor": (255, 230, 90),
    "gold": (231, 190, 94),
    "white": (244, 236, 223),
    "black": (20, 16, 30),
    
    # Map highlights (with alpha)
    "move_hl": (70, 130, 220, 100),
    # Range overlays drawn on textured tiles: translucent fill + solid edge.
    "move_fill": (50, 120, 255, 85),
    "move_edge": (170, 210, 255),
    "atk_fill": (235, 45, 45, 105),
    "atk_edge": (255, 160, 140),
    "atk_hl": (210, 60, 60, 100),
    "capture_hl": (255, 215, 0, 110),
    "heal_hl": (60, 200, 80, 100),
}

TEAM_COLOR = {
    "player": C["blue_light"],
    "enemy": C["red_light"],
    "ally": C["green_light"],
    "npc": C["gold"],
    "neutral": C["dim"],
}

TEAM_DIM = {
    "player": C["blue"],
    "enemy": C["red"],
    "ally": C["green"],
}


# ─── Game Phases ───

class Phase(Enum):
    """Complete game state enumeration"""
    # Main menu
    TITLE = auto()
    LOAD = auto()
    LEVEL_SELECT = auto()
    CONTROLS = auto()
    SETTINGS = auto()
    
    # Chapter progression
    CHAPTER_START = auto()
    BASE_CAMP = auto()
    IDLE = auto()
    SELECTED = auto()
    MOVED = auto()
    FORECAST = auto()
    
    # UI panels
    STAT = auto()
    INVENTORY = auto()
    BIO = auto()
    FAMILY = auto()
    SKILLS = auto()
    
    # Combat
    LEVEL_UP = auto()
    COMBAT_ANIM = auto()
    ENEMY = auto()
    MOVING = auto()      # a unit is walking along its path
    CONFIRM = auto()     # modal yes/no window
    EPILOGUE = auto()    # what became of everyone, after the last chapter
    
    # Progression
    CHAPTER_END = auto()
    SAVE = auto()
    VICTORY = auto()
    DEFEAT = auto()
    
    # Campaign screens between battles (campaign.play.CampaignFlow.screen says which)
    CAMPAIGN = auto()

    # Special
    CUTSCENE = auto()
    TUTORIAL = auto()
    DIALOGUE = auto()


# ─── Input Bindings ───

# Primary key binding → first entry shown in Controls screen; list = multi-bind.
DEFAULT_KEYS: dict[str, list[int]] = {
    "up": [pygame.K_w, pygame.K_UP],
    "down": [pygame.K_s, pygame.K_DOWN],
    "left": [pygame.K_a, pygame.K_LEFT],
    "right": [pygame.K_d, pygame.K_RIGHT],
    "confirm": [pygame.K_z, pygame.K_RETURN],
    "cancel": [pygame.K_x, pygame.K_ESCAPE],
    "end_turn": [pygame.K_SPACE],
    "stat": [pygame.K_c],
    "bio": [pygame.K_b],
    "family": [pygame.K_f],
    "inventory": [pygame.K_i],
    "skills": [pygame.K_k],
    "settings": [pygame.K_BACKSPACE],
    "save": [pygame.K_F5],
    "enemy_range": [pygame.K_e],
    "load": [pygame.K_F9],
    "talk": [pygame.K_t],
    "sentiment": [pygame.K_TAB],
}

ACTION_LABELS: dict[str, str] = {
    "up": "Move Up",
    "down": "Move Down",
    "left": "Move Left",
    "right": "Move Right",
    "confirm": "Confirm / Select",
    "cancel": "Cancel / Back",
    "end_turn": "End Turn",
    "stat": "View Stats",
    "bio": "View Bio",
    "family": "View Family",
    "inventory": "Open Inventory",
    "skills": "View Skills",
    "settings": "Settings Menu",
    "save": "Quicksave",
    "enemy_range": "Toggle Enemy Range",
    "load": "Quickload",
    "talk": "Talk (campaign)",
    "sentiment": "Where the army stands (campaign)",
}


# ─── Chapter Configuration ───

CHAPTER_IDS: list[int] = [1, 2]  # Extend when new chapters are added

CHAPTER_INFO = {
    1: {
        "name": "The Start",
        "objective": "Defeat all enemies",
        "turns_limit": 20,
        "bgm": "theme_chapter1",
    },
    2: {
        "name": "Expanding Threats",
        "objective": "Seize the fort",
        "turns_limit": 25,
        "bgm": "theme_chapter2",
    },
}


# ─── Difficulty Settings ───

class Difficulty(Enum):
    EASY = "easy"
    NORMAL = "normal"
    HARD = "hard"
    LUNATIC = "lunatic"


DIFFICULTY_SETTINGS = {
    Difficulty.EASY: {
        "enemy_stat_mult": 0.8,
        "enemy_exp_mult": 1.0,
        "player_exp_mult": 1.2,
        "permadeath": False,
    },
    Difficulty.NORMAL: {
        "enemy_stat_mult": 1.0,
        "enemy_exp_mult": 1.0,
        "player_exp_mult": 1.0,
        "permadeath": False,
    },
    Difficulty.HARD: {
        "enemy_stat_mult": 1.2,
        "enemy_exp_mult": 1.5,
        "player_exp_mult": 0.8,
        "permadeath": True,
    },
    Difficulty.LUNATIC: {
        "enemy_stat_mult": 1.5,
        "enemy_exp_mult": 2.0,
        "player_exp_mult": 0.6,
        "permadeath": True,
    },
}


# ─── UI Drawing Helpers ───

def _alpha_rect(surf: pygame.Surface, color: tuple, rect: pygame.Rect) -> None:
    """Draw a rectangle with alpha transparency"""
    s = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    s.fill(color)
    surf.blit(s, rect.topleft)


def _hp_color(pct: float) -> tuple:
    """Get HP bar color based on percentage (green -> yellow -> red)"""
    if pct > 0.5:
        return (int(120 * (1 - pct) * 2 + 60), 200, 80)
    else:
        return (200, int(160 * pct * 2 + 40), 40)


def _exp_color(pct: float) -> tuple:
    """Get EXP bar color (cyan -> white)"""
    return (int(100 * pct + 50), 200, 255)


def _wrap(text: str, max_chars: int) -> list[str]:
    """Wrap text to fit within max_chars per line"""
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > max_chars:
            if cur.strip():
                lines.append(cur.rstrip())
            cur = w + " "
        else:
            cur += w + " "
    if cur.strip():
        lines.append(cur.rstrip())
    return lines


def _truncate(text: str, max_width: int, font) -> str:
    """Truncate text to fit within max_width pixels"""
    while font.get_rect(text).width > max_width and len(text) > 1:
        text = text[:-1] + "…"
    return text


# ─── Game Configuration ───

class GameConfig:
    """Central game configuration"""
    
    # Audio
    MASTER_VOLUME = 0.8
    MUSIC_VOLUME = 0.6
    SFX_VOLUME = 0.7
    
    # Display
    FULLSCREEN = False
    VSYNC = True
    SHOW_FPS = True
    
    # Gameplay
    DIFFICULTY = Difficulty.NORMAL
    PERMADEATH_ENABLED = False
    ANIMATIONS_SPEED = 1.0  # 0.5x, 1.0x, 2.0x
    SHOW_TERRAIN_STATS = True
    SHOW_ENEMY_FORECAST = True
    
    # Accessibility
    COLORBLIND_MODE = False
    TEXT_SCALE = 1.0
    SHOW_SUBTITLES = True
    
    @classmethod
    def to_dict(cls) -> dict:
        """Export config as dictionary"""
        return {
            "master_volume": cls.MASTER_VOLUME,
            "music_volume": cls.MUSIC_VOLUME,
            "sfx_volume": cls.SFX_VOLUME,
            "fullscreen": cls.FULLSCREEN,
            "vsync": cls.VSYNC,
            "show_fps": cls.SHOW_FPS,
            "difficulty": cls.DIFFICULTY.value,
            "permadeath": cls.PERMADEATH_ENABLED,
            "animations_speed": cls.ANIMATIONS_SPEED,
            "show_terrain_stats": cls.SHOW_TERRAIN_STATS,
            "show_enemy_forecast": cls.SHOW_ENEMY_FORECAST,
            "colorblind_mode": cls.COLORBLIND_MODE,
            "text_scale": cls.TEXT_SCALE,
            "show_subtitles": cls.SHOW_SUBTITLES,
        }

    @classmethod
    def from_dict(cls, data: dict) -> None:
        """Load config from dictionary"""
        cls.MASTER_VOLUME = data.get("master_volume", 0.8)
        cls.MUSIC_VOLUME = data.get("music_volume", 0.6)
        cls.SFX_VOLUME = data.get("sfx_volume", 0.7)
        cls.FULLSCREEN = data.get("fullscreen", False)
        cls.VSYNC = data.get("vsync", True)
        cls.SHOW_FPS = data.get("show_fps", True)
        cls.DIFFICULTY = Difficulty(data.get("difficulty", "normal"))
        cls.PERMADEATH_ENABLED = data.get("permadeath", False)
        cls.ANIMATIONS_SPEED = data.get("animations_speed", 1.0)
        cls.SHOW_TERRAIN_STATS = data.get("show_terrain_stats", True)
        cls.SHOW_ENEMY_FORECAST = data.get("show_enemy_forecast", True)
        cls.COLORBLIND_MODE = data.get("colorblind_mode", False)
        cls.TEXT_SCALE = data.get("text_scale", 1.0)
        cls.SHOW_SUBTITLES = data.get("show_subtitles", True)
