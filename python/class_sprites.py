"""
class_sprites.py - Maps a Unit's class to one of the sprite keys that
actually have art in assets.py's SPRITE_KEY_MAP.

FIXES the `from core.unit_classes import CLASSES` crash in ui_panel.py and
ui_combat_animator.py (both did `CLASSES.get(unit.unit_class).sprite_key`).

Unlike class_growths.py, this is NOT a "generate data via formula" fix —
sprite art is a real asset, and only 8 sprite keys actually exist
(assets.py's SPRITE_KEY_MAP: Swordsman, Shieldman, Lancer, Spearman,
Archer, Crossbowman, Cavalry, Paladin). There is no art for the other 112
classes, and inventing a key that doesn't exist in SPRITE_KEY_MAP would
just move the crash from an import error to a silent blank sprite. So this
resolves as far as real data allows and no further:

  1. Exact class-name match against an existing sprite key, if any (only
     "Lancer" and "Paladin" match this way — both are real class_tree.py
     class names, not invented).
  2. A conservative weapon-type mapping, ONLY for weapon types with a
     clearly-corresponding physical sprite (sword/lance/bow). Axe,
     hammer, dagger, tome, and staff have no matching sprite archetype
     among the 8 that exist — mapping them to the nearest existing one
     (e.g. tome -> some melee sprite) would be a visually wrong guess
     dressed up as a real fix, so they fall through to (3) instead.
  3. "Swordsman" fallback — this is not new: it's the same fallback
     ui_panel.py/ui_combat_animator.py already had for a missing lookup,
     just reached through a real function now instead of a broken import.
"""

from class_tree import CLASS_TREE

_REAL_SPRITE_KEYS = {
    "Swordsman", "Shieldman", "Lancer", "Spearman",
    "Archer", "Crossbowman", "Cavalry", "Paladin",
}

# Only weapon types with a defensible 1:1 physical analog among the 8 real
# sprites. Left out on purpose: axe, hammer, dagger, tome, staff — no
# existing sprite represents any of these well enough to claim as a fix
# rather than a guess.
_WEAPON_TO_SPRITE = {
    "sword": "Swordsman",
    "lance": "Lancer",
    "bow": "Archer",
}


def _normalize(unit_class: str) -> str:
    """Same normalization promotion.py/class_growths.py use."""
    slug = unit_class.lower().replace("-", "_").replace(" ", "_")
    if slug in CLASS_TREE:
        return slug
    for node in CLASS_TREE.values():
        if node.name.lower() == unit_class.lower():
            return node.id
    return slug


def get_sprite_key(unit_class: str, default: str = "Swordsman") -> str:
    node = CLASS_TREE.get(_normalize(unit_class))
    if node is None:
        return default

    if node.name in _REAL_SPRITE_KEYS:
        return node.name

    for w in node.weapon_types:
        sprite = _WEAPON_TO_SPRITE.get(w.value)
        if sprite:
            return sprite

    return default
