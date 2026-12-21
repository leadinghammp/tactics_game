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
    _ASSET_DIR / "graphics" / "human_sprites.png",
    _ASSET_DIR / "human_sprites.png",
    _ASSET_DIR.parent / "human_sprites.png",
    Path("human_sprites.png"),
    Path("assets/human_sprites.png"),
    Path("graphics/human_sprites.png"),
]

TILE_SHEET_PATHS = [
    _ASSET_DIR / "graphics" / "sample_tiles.png",
    _ASSET_DIR / "sample_tiles.png",
    _ASSET_DIR.parent / "sample_tiles.png",
    Path("sample_tiles.png"),
    Path("assets/sample_tiles.png"),
    Path("graphics/sample_tiles.png"),
]


# ─── Sprite Configuration ───

# human_sprites.png is a 1536×1024 *labelled reference sheet*, not a packed
# atlas: an opaque dark background, a label column on the left, and outlined
# cells of varying size. The "(16x16)" / "(32x32)" captions describe the
# art's nominal resolution, NOT pixel sizes in this file - on the sheet a
# foot unit is roughly 75px tall and a mounted unit roughly 150px.
#
# Layout (measured from the cell outlines), 8 rows:
#   rows 0-5  foot units,    4 walk cells + 3 attack cells
#   rows 6-7  mounted units, 4 walk cells + 3 attack cells (wider/taller)
# Spans below are the cell interiors, (first_px, last_px) inclusive.
SPRITE_ROW_Y = [
    (44, 139), (147, 237), (246, 336), (344, 431), (440, 524), (533, 613),
    (621, 780), (790, 968),
]
_FOOT_WALK_X = [(161, 311), (316, 473), (478, 636), (640, 799)]
_FOOT_ATTACK_X = [(863, 1047), (1052, 1247), (1252, 1441)]
_MOUNT_WALK_X = [(159, 315), (319, 481), (486, 646), (650, 809)]
SPRITE_CELL_X = {
    # row index -> {anim: [x spans]}
    **{r: {"walk": _FOOT_WALK_X, "attack": _FOOT_ATTACK_X} for r in range(6)},
    6: {"walk": _MOUNT_WALK_X, "attack": [(856, 1047), (1051, 1255), (1260, 1487)]},
    7: {"walk": _MOUNT_WALK_X, "attack": [(856, 1044), (1049, 1261), (1265, 1487)]},
}
SPRITE_CELL_INSET = 3           # skip the anti-aliased cell outline
SPRITE_BG_COLOR = (11, 15, 18)  # sheet background (opaque, keyed out on load)
SPRITE_BG_TOLERANCE = 5
SPRITE_BG_MIN_POCKET = 24       # enclosed background areas this big are holes
SPRITE_OUTLINE_PX = 5           # black runs thicker than 2x this are backdrop, not outline

# sprite key -> (row index, nominal art size)
SPRITE_KEY_MAP = {
    "Swordsman": (0, 16), "Shieldman": (1, 16), "Lancer": (2, 16),
    "Spearman": (3, 16), "Archer": (4, 16), "Crossbowman": (5, 16),
    "Cavalry": (6, 32), "Paladin": (7, 32),
}

ANIM_FRAMES = {"walk": 4, "attack": 3}

# The sheet's art is all blue-uniformed. Other teams reuse it with the
# uniform recoloured: team -> function mapping a uniform pixel's (r, g, b).
TEAM_UNIFORM_SWAP = {
    "enemy": lambda r, g, b: (min(255, int(b * 1.5) + 25), g // 2, r // 2),   # blue -> red
    "ally": lambda r, g, b: (r // 2, min(255, int(b * 1.15) + 15), g // 2),   # blue -> green
    # campaign sides: neutrals in undyed grey, protected NPCs in ochre
    "neutral": lambda r, g, b: ((r + g + b) // 3 + 12,) * 3,                    # blue -> grey
    "npc": lambda r, g, b: (min(255, b + 30), int(b * 0.75), g // 3),          # blue -> ochre
}


# ─── Tile Configuration ───

# sample_tiles.png is a 1254×1254 canvas, but only the top-left 1098×603 holds
# art (the rest is black). That area is a 9×5 grid of roughly 122×120 cells
# separated by dark seams of uneven width, so cells are addressed with
# measured spans (first_px, last_px inclusive) rather than col * width.
TILE_WIDTH = 122
TILE_HEIGHT = 120
TILE_COLS = 9
TILE_ROWS = 5
TOTAL_TILES = TILE_COLS * TILE_ROWS
TILE_COL_X = [
    (2, 117), (123, 238), (243, 361), (366, 484), (488, 607),
    (611, 730), (734, 852), (856, 975), (979, 1096),
]
TILE_ROW_Y = [(2, 112), (120, 234), (240, 358), (363, 478), (483, 601)]


def _cell(col: int, row: int, span: int = 1) -> tuple[int, int, int, int]:
    """Sheet rect (x, y, w, h) of `span` horizontally adjacent grid cells."""
    x0, x1 = TILE_COL_X[col][0], TILE_COL_X[col + span - 1][1]
    y0, y1 = TILE_ROW_Y[row]
    return (x0, y0, x1 - x0 + 1, y1 - y0 + 1)


# The rocky hills span two grid cells with a dark seam between them; each is
# described as its two halves (seam excluded), which get_tile() joins.
_HILL_ROW1 = ((856, 120, 118, 115), (980, 120, 117, 115))
_HILL_ROW2 = ((856, 240, 118, 119), (980, 240, 117, 119))

# Terrain tile_id (map_engine.TerrainDef.tile_id) -> sheet rects, one per
# visual variant (a variant may be a tuple of rects to join side by side).
# The sheet's hills and ponds are two cells wide; hills are taken whole (and
# squeezed into one map cell by the caller's scaling), water uses the
# shoreless interior of the first pond so adjacent water cells join.
# The sheet has NO art for village(4), fort(5), wall(6), door(7), stairs(8):
# get_tile() returns None for those and the map draws its colour fallback.
TERRAIN_TILE_RECTS: dict[int, list[tuple]] = {
    0: [_cell(0, 0)] * 9 + [_cell(1, 0), _cell(2, 0), _cell(3, 0), _cell(4, 0)],  # grass (mostly plain)
    1: [_cell(2, 3), _cell(3, 3), _cell(4, 3), _cell(5, 3), _cell(6, 3)],        # forest
    2: [_HILL_ROW1, _HILL_ROW2],                                                  # mountain
    3: [(16, 512, 96, 86)],                                                       # water
    9: [_cell(5, 4)],                                                             # road
}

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

    def get_sprite_frame(self, sprite_key: str, anim: str = "walk", frame: int = 0,
                         team: str = "player") -> Optional[pygame.Surface]:
        """
        Sprite frame as a square, transparent-background surface (cached).

        The sheet only has blue-uniformed art; `team` "enemy" / "ally"
        returns the same frame with the uniform recoloured red / green.
        """
        if not self._sprite_sheet:
            return None

        if team in TEAM_UNIFORM_SWAP:
            cache_key = f"sp_{sprite_key}_{anim}_{frame}_{team}"
            if cache_key not in self._cache:
                base = self.get_sprite_frame(sprite_key, anim, frame)
                self._cache[cache_key] = self._recolor_uniform(base, team) if base else None
            return self._cache[cache_key]

        cache_key = f"sp_{sprite_key}_{anim}_{frame}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        sprite_info = SPRITE_KEY_MAP.get(sprite_key)
        if not sprite_info or frame >= ANIM_FRAMES.get(anim, 0):
            return self._cache.setdefault(cache_key, None)

        row_idx, _nominal = sprite_info
        try:
            frames = self._sprite_row_frames(row_idx, anim)
        except (ValueError, IndexError, KeyError, pygame.error):
            frames = []
        surf = frames[frame] if frame < len(frames) else None
        self._cache[cache_key] = surf
        return surf

    def _sprite_row_frames(self, row_idx: int, anim: str) -> list[pygame.Surface]:
        """
        Cut every frame of one (row, anim) strip out of the reference sheet.

        Each cell is cropped to its interior, the opaque sheet background is
        made transparent, and the figure is pasted onto a square transparent
        canvas shared by the whole strip (feet on the bottom edge), so frames
        can be scaled to any square size without distortion or size jitter.
        Walk frames are centred; attack frames keep the body on the left
        because the weapon swing extends to the right.
        """
        strip_key = f"strip_{row_idx}_{anim}"
        if strip_key in self._cache:
            return self._cache[strip_key]

        y0, y1 = SPRITE_ROW_Y[row_idx]
        inset = SPRITE_CELL_INSET
        cut: list[pygame.Surface] = []
        for x0, x1 in SPRITE_CELL_X[row_idx][anim]:
            rect = pygame.Rect(x0 + inset, y0 + inset,
                               x1 - x0 + 1 - 2 * inset, y1 - y0 + 1 - 2 * inset)
            cut.append(self._key_out_background(self._sprite_sheet.subsurface(rect)))

        side = max(max(s.get_size()) for s in cut)
        frames = []
        for s in cut:
            canvas = pygame.Surface((side, side), pygame.SRCALPHA)
            x = (side - s.get_width()) // 2 if anim == "walk" else 0
            canvas.blit(s, (x, side - s.get_height()))
            frames.append(canvas)
        self._cache[strip_key] = frames
        return frames

    @staticmethod
    def _recolor_uniform(frame: pygame.Surface, team: str) -> pygame.Surface:
        """Copy of `frame` with blue-dominant (uniform/banner) pixels moved to the team hue."""
        recolor = TEAM_UNIFORM_SWAP[team]
        out = frame.copy()
        out.lock()
        for y in range(out.get_height()):
            for x in range(out.get_width()):
                px = out.get_at((x, y))
                # Uniform blues have B clearly above R and G; steel, skin,
                # leather and horse browns do not, so they are left alone.
                if px.a and px.b > px.r + 12 and px.b >= px.g:
                    out.set_at((x, y), (*recolor(px.r, px.g, px.b), px.a))
        out.unlock()
        return out

    @staticmethod
    def _key_out_background(cell: pygame.Surface) -> pygame.Surface:
        """
        Return the figure in `cell` on a transparent background, cropped to
        its bounding box. Background-coloured regions are removed only when
        they reach the cell edge or are large enclosed pockets, so the dark
        outline and small dark details inside the figure survive.
        """
        w, h = cell.get_size()
        tol = SPRITE_BG_TOLERANCE
        bg_like = pygame.mask.from_threshold(cell, SPRITE_BG_COLOR, (tol, tol, tol, 255))
        figure = pygame.mask.Mask((w, h))
        for comp in bg_like.connected_components():
            rects = comp.get_bounding_rects()
            if not rects:
                continue
            box = rects[0].unionall(rects[1:])
            touches_edge = box.left <= 0 or box.top <= 0 or box.right >= w or box.bottom >= h
            # Also drop sizeable enclosed pockets (e.g. between bow and string).
            if touches_edge or comp.count() >= SPRITE_BG_MIN_POCKET:
                figure.draw(comp, (0, 0))
        figure.invert()

        # The sheet also has solid black patches behind some figures (e.g.
        # between an archer's bow and string). They are the same colour as
        # the outline, so they are told apart by thickness: erode the black
        # mask until outlines vanish, regrow what is left, and remove it.
        black = pygame.mask.from_threshold(cell, (0, 0, 0), (9, 9, 9, 255))
        r = SPRITE_OUTLINE_PX
        ring = [(dx, dy) for dx in (-r, 0, r) for dy in (-r, 0, r) if dx or dy]
        core = black
        for off in ring:
            core = core.overlap_mask(black, off)
        if core.count():
            patch = pygame.mask.Mask((w, h))
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    patch.draw(core, (dx, dy))
            figure.erase(patch.overlap_mask(black, (0, 0)), (0, 0))

        # Drop stray specks (sheet noise) so they don't inflate the bounds.
        solid = pygame.mask.Mask((w, h))
        for comp in figure.connected_components(12):
            solid.draw(comp, (0, 0))
        rects = solid.get_bounding_rects()
        if not rects:
            return pygame.Surface((1, 1), pygame.SRCALPHA)
        box = rects[0].unionall(rects[1:])
        out = pygame.Surface((w, h), pygame.SRCALPHA)
        solid.to_surface(out, setsurface=cell, unsetcolor=(0, 0, 0, 0))
        return out.subsurface(box).copy()

    # ─── Tile Loading ───

    def get_tile(self, tile_id: int, scale: int = 1, variant: int = 0) -> Optional[pygame.Surface]:
        """
        Terrain tile for a map_engine TerrainDef.tile_id (0=grass, 1=forest,
        2=mountain, 3=water, 9=road), at sheet resolution times `scale`.

        `variant` picks one of the terrain's alternative looks (any int; it
        wraps). Returns None when the sheet has no art for that terrain, so
        callers can fall back to a flat colour.
        """
        rects = TERRAIN_TILE_RECTS.get(tile_id)
        if not self._tile_sheet or not rects:
            return None
        return self._sheet_rect(rects[variant % len(rects)], scale)

    def get_tile_variants(self, tile_id: int) -> int:
        """Number of visual variants get_tile() has for a terrain tile_id."""
        return len(TERRAIN_TILE_RECTS.get(tile_id, ()))

    def get_sheet_cell(self, index: int, scale: int = 1) -> Optional[pygame.Surface]:
        """Raw tile-sheet grid cell by index (row * TILE_COLS + col, 0..44)."""
        if not self._tile_sheet or not 0 <= index < TOTAL_TILES:
            return None
        return self._sheet_rect(_cell(index % TILE_COLS, index // TILE_COLS), scale)

    def _sheet_rect(self, rect: tuple, scale: int = 1) -> Optional[pygame.Surface]:
        """Cut (x, y, w, h) - or several such rects joined left to right - from the tile sheet."""
        cache_key = f"tile_{rect}_{scale}"
        if cache_key in self._cache:
            return self._cache[cache_key]
        try:
            if isinstance(rect[0], tuple):
                parts = [self._tile_sheet.subsurface(pygame.Rect(r)) for r in rect]
                surf = pygame.Surface((sum(p.get_width() for p in parts), parts[0].get_height()))
                x = 0
                for p in parts:
                    surf.blit(p, (x, 0))
                    x += p.get_width()
                rect = (0, 0, *surf.get_size())
            else:
                surf = self._tile_sheet.subsurface(pygame.Rect(rect))
            if scale != 1:
                surf = pygame.transform.scale(surf, (rect[2] * scale, rect[3] * scale))
        except (ValueError, pygame.error):
            surf = None
        self._cache[cache_key] = surf
        return surf

    def get_tile_by_name(self, tile_name: str, scale: int = 1) -> Optional[pygame.Surface]:
        """Get a raw sheet cell by name ("tile_0" .. "tile_44")"""
        index = NAMED_TILES.get(tile_name)
        return self.get_sheet_cell(index, scale) if index is not None else None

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
