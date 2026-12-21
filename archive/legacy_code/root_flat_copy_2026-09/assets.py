"""
Asset registry: sprite and tile loading with caching.

Supports multiple search paths and graceful fallback to None.
All methods are well-optimized with single-level caching.
"""
from pathlib import Path
from typing import Optional

import pygame


# ─── Asset Search Paths ───

_ASSET_DIR = Path(__file__).resolve().parent

SPRITE_SHEET_PATHS = [
    _ASSET_DIR / "human_sprites.png",
    _ASSET_DIR.parent / "human_sprites.png",
    Path("human_sprites.png"),
    Path("assets/human_sprites.png"),
    Path("graphics/human_sprites.png"),
]

TILE_SHEET_PATHS = [
    _ASSET_DIR / "sample_tiles.png",
    _ASSET_DIR.parent / "sample_tiles.png",
    Path("sample_tiles.png"),
    Path("assets/sample_tiles.png"),
    Path("graphics/sample_tiles.png"),
]


# ─── Sprite Configuration ───

# human_sprites.png: 1536×1024, 8 rows (6 @ 16×16, 2 @ 32×32)
SPRITE_WALK_FRAME_X = [215, 375, 540, 700]
SPRITE_ATTACK_FRAME_X = [1130, 1325]
SPRITE_ROW_Y_CENTER = 60
SPRITE_ROW_H = 122

SPRITE_KEY_MAP = {
    "Swordsman": (0, 16), "Shieldman": (1, 16), "Lancer": (2, 16),
    "Spearman": (3, 16), "Archer": (4, 16), "Crossbowman": (5, 16),
    "Cavalry": (6, 32), "Paladin": (7, 32),
}

ANIM_FRAMES = {"walk": 4, "attack": 2}


# ─── Tile Configuration ───

# sample_tiles.png: 1254×1254, 9×5 grid of 120×120 tiles
TILE_WIDTH = 120
TILE_HEIGHT = 120
TILE_COLS = 9
TILE_ROWS = 5
TOTAL_TILES = TILE_COLS * TILE_ROWS

TILE_ID_RANGES = {
    "row0": (0, 8), "row1": (9, 17), "row2": (18, 26),
    "row3": (27, 35), "row4": (36, 44),
}

NAMED_TILES = {f"tile_{i}": i for i in range(45)}


class AssetRegistry:
    """Centralized asset manager for sprites and tiles with caching."""
    
    def __init__(self, sprite_path: Optional[str] = None, tile_path: Optional[str] = None):
        self._sprite_sheet: Optional[pygame.Surface] = None
        self._tile_sheet: Optional[pygame.Surface] = None
        self._cache: dict[str, pygame.Surface] = {}
        
        self._load_sheet("sprite", SPRITE_SHEET_PATHS, sprite_path, self._set_sprite_sheet)
        self._load_sheet("tile", TILE_SHEET_PATHS, tile_path, self._set_tile_sheet)

    def _load_sheet(self, name: str, paths: list[Path], override: Optional[str],
                    setter: callable) -> None:
        """Load image sheet with fallback to multiple paths"""
        candidates = ([override] if override else []) + paths
        for path in candidates:
            if Path(path).exists():
                try:
                    surface = pygame.image.load(path).convert_alpha()
                    setter(surface)
                    print(f"[AssetRegistry] Loaded {name} sheet: {path} ({surface.get_width()}x{surface.get_height()})")
                    return
                except (pygame.error, Exception) as e:
                    print(f"[AssetRegistry] Failed to load {name} sheet {path}: {e}")
        print(f"[AssetRegistry] WARNING: {name} sheet not found")

    def _set_sprite_sheet(self, surface: pygame.Surface) -> None:
        self._sprite_sheet = surface

    def _set_tile_sheet(self, surface: pygame.Surface) -> None:
        self._tile_sheet = surface

    # ─── Sprite Loading ───

    def get_sprite_frame(self, sprite_key: str, anim: str = "walk", frame: int = 0) -> Optional[pygame.Surface]:
        """Extract sprite frame with caching"""
        if not self._sprite_sheet:
            return None

        cache_key = f"sp_{sprite_key}_{anim}_{frame}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        sprite_info = SPRITE_KEY_MAP.get(sprite_key)
        if not sprite_info or frame >= ANIM_FRAMES.get(anim, 0):
            return self._cache.setdefault(cache_key, None)

        row_idx, frame_size = sprite_info
        frame_x = (SPRITE_WALK_FRAME_X if anim == "walk" else SPRITE_ATTACK_FRAME_X)[frame]
        frame_y = row_idx * SPRITE_ROW_H + SPRITE_ROW_Y_CENTER
        
        try:
            surf = self._sprite_sheet.subsurface(
                pygame.Rect(frame_x - frame_size // 2, frame_y - frame_size // 2, frame_size, frame_size)
            )
            self._cache[cache_key] = surf
            return surf
        except (ValueError, pygame.error):
            self._cache[cache_key] = None
            return None

    # ─── Tile Loading ───

    def get_tile(self, tile_id: int, scale: int = 1) -> Optional[pygame.Surface]:
        """Extract tile with optional scaling and caching"""
        if not self._tile_sheet:
            return None

        cache_key = f"tile_{tile_id}_{scale}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        tile_id = max(0, min(tile_id, TOTAL_TILES - 1))
        col, row = tile_id % TILE_COLS, tile_id // TILE_COLS
        
        try:
            surf = self._tile_sheet.subsurface(
                pygame.Rect(col * TILE_WIDTH, row * TILE_HEIGHT, TILE_WIDTH, TILE_HEIGHT)
            )
            if scale != 1:
                surf = pygame.transform.scale(surf, (TILE_WIDTH * scale, TILE_HEIGHT * scale))
            self._cache[cache_key] = surf
            return surf
        except (ValueError, pygame.error):
            self._cache[cache_key] = None
            return None

    def get_tile_by_name(self, tile_name: str, scale: int = 1) -> Optional[pygame.Surface]:
        """Get tile by name"""
        tile_id = NAMED_TILES.get(tile_name)
        return self.get_tile(tile_id, scale) if tile_id is not None else None

    # ─── UI Element Stubs (TODO) ───

    def get_cursor(self, frame: int = 0) -> Optional[pygame.Surface]:
        """TODO: Cursor animation frames"""
        return None

    def get_range_tile(self, kind: str = "blue_half") -> Optional[pygame.Surface]:
        """TODO: Movement/attack range overlays"""
        return None

    # ─── Utility ───

    @staticmethod
    def list_sprites() -> list[str]:
        return list(SPRITE_KEY_MAP.keys())

    @staticmethod
    def list_animations() -> list[str]:
        return list(ANIM_FRAMES.keys())

    @staticmethod
    def get_frame_count(anim: str) -> int:
        return ANIM_FRAMES.get(anim, 0)

    @staticmethod
    def list_tile_names() -> list[str]:
        return sorted(NAMED_TILES.keys())

    @staticmethod
    def get_tile_ranges() -> dict:
        return TILE_ID_RANGES.copy()

    def clear_cache(self) -> None:
        """Clear sprite/tile cache"""
        self._cache.clear()

    def get_cache_stats(self) -> dict:
        """Get cache statistics"""
        return {
            "cached_items": len(self._cache),
            "memory_estimate_mb": len(self._cache) * 0.001,
        }
