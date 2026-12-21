"""
map_units.py - the on-map unit sprites, one sheet per class.

graphics/map_units/<key>.png + <key>.json are built by
asset_pipeline/map_sprites/classgen.py: 32x32 frames on the tiles' own 32 px
grid (feet on row 29), named <clip>_<facing>_<n>:

  idle_down_0..1                 standing (frame 1 blinks)
  walk_<facing>_0..3             facing = down, left, right, up
  <combat>_<facing>_0            windup, slash, follow, block, parry, hurt

The 29 classes are the campaign's (campaign/classes.py): 9 player classes,
11 enemy archetypes and 9 non-combatants. Any other class name (promotions,
old maps) falls back by weapon type to the base class carrying that weapon,
and only then to None (the caller keeps its old sprite path).
"""
import json
from pathlib import Path
from typing import Optional

import pygame

DIR = Path(__file__).resolve().parent / "graphics" / "map_units"
CELL = 32
COMBAT = ("windup", "slash", "follow", "block", "parry", "hurt")

# unit_class as the game spells it -> sheet key
ALIASES = {"cavalier_rider": "rider", "knight_warden": "warden", "man-at-arms": "man_at_arms"}
WEAPON_FALLBACK = {"sword": "cavalier", "lance": "templar", "bow": "yeoman", "tome": "thaumaturge",
                   "staff": "chaplain", "dagger": "footpad", "axe": "man_at_arms", "hammer": "artificer"}

_sheets: dict = {}
_keys: dict = {}


def available() -> set:
    return {p.stem for p in DIR.glob("*.png")}


def class_key(unit_class: str) -> Optional[str]:
    """the sheet for a unit class, or None when there is no new art for it"""
    if unit_class in _keys:
        return _keys[unit_class]
    have = available()
    slug = unit_class.lower().strip()
    slug = ALIASES.get(slug, slug)
    slug = ALIASES.get(slug.replace("-", "_").replace(" ", "_"), slug.replace("-", "_").replace(" ", "_"))
    key = slug if slug in have else None
    if key is None:
        try:
            from class_sprites import _normalize
            from class_tree import CLASS_TREE
            node = CLASS_TREE.get(_normalize(unit_class))
            for w in (node.weapon_types if node else []):
                if WEAPON_FALLBACK.get(w.value) in have:
                    key = WEAPON_FALLBACK[w.value]
                    break
        except ImportError:
            pass
    _keys[unit_class] = key
    return key


def frame_name(anim: str, facing: str = "down", frame: int = 0) -> str:
    facing = facing if facing in ("down", "left", "right", "up") else "down"
    if anim == "walk":
        return f"walk_{facing}_{frame % 4}"
    if anim == "attack":
        anim = "slash"
    if anim in COMBAT:
        return f"{anim}_{facing}_0"
    return f"idle_down_{frame % 2}"


def frame(key: str, name: str) -> Optional[pygame.Surface]:
    """one 32x32 frame of a class sheet (transparent background), or None"""
    if key not in _sheets:
        try:
            sheet = pygame.image.load(str(DIR / f"{key}.png"))
            sheet = sheet.convert_alpha() if pygame.display.get_surface() else sheet
            atlas = json.loads((DIR / f"{key}.json").read_text())
        except (pygame.error, FileNotFoundError, json.JSONDecodeError):
            _sheets[key] = None
            return None
        _sheets[key] = (sheet, atlas, {})
    entry = _sheets[key]
    if entry is None:
        return None
    sheet, atlas, cut = entry
    if name not in cut:
        rect = atlas.get(name) or atlas.get("idle_down_0")
        cut[name] = sheet.subsurface(pygame.Rect(*rect)).copy() if rect else None
    return cut[name]


def facing_of(dx: float, dy: float) -> str:
    """screen direction of a step -> sheet facing"""
    if abs(dx) > abs(dy):
        return "right" if dx > 0 else "left"
    return "down" if dy >= 0 else "up"
