"""
unit_factory.py - Builds real, combat-ready Unit objects for both sides
of a battle from roster/chapter data.

FIXES the biggest remaining gap found by the code audit: tactics_mode.py's
start_chapter() populates self.enemy_units correctly (via level_scaling.py's
get_scaled_enemy()/get_scaled_boss(), wired in an earlier pass), but
self.player_units was never populated anywhere in the game loop — there is
no roster-selection screen anywhere in this codebase to source player
units from, so every chapter's player side was silently empty.

This module doesn't build that screen (a real UI feature, out of scope
here). It builds the piece underneath where that screen would eventually
plug in: given a chapter number, decide which recruited characters
deploy and turn each into a real Unit with correct stats/inventory/
position, using ONLY real, existing data (character_roster.py's
starting_stats/starting_equipment, items.py's build_starting_inventory(),
level_scaling.py's own HP-scaling formula for the one piece of missing
data — starting HP, which character_roster.py's CharacterRoster has no
field for at all).
"""

from typing import Optional

# Placeholder deployment heuristic, clearly not a real roster-selection
# UI: with cumulative recruitment reaching 21 characters by Chapter 5,
# "deploy everyone recruited so far" would put more player units on the
# map than most tactics-RPG squad sizes ever use, and would keep growing
# every chapter. Capped at a fixed squad size, taking the lowest
# character_ids first (roughly "your original/most-established party")
# until a real selection screen exists to make this a real choice.
DEFAULT_SQUAD_SIZE = 8

# Enemy/boss unit_class values (per maps.py's EnemyUnit and
# level_scaling.py's BossDefinition.base_class) are simple archetype
# strings ("brigand", "archer", "knight", "mage"), not real class_tree.py
# class ids -- there's no starting_equipment data for them anywhere the
# way there is for roster characters. Maps each archetype to a real,
# existing Weapon item (items.py) matching its obvious real-world
# analog, the same "ground it in what already exists, don't invent"
# approach class_sprites.py used for the sprite-key equivalent of this
# problem. "mage" defaults to fire_tome specifically because it's the
# first tome alphabetically among items.py's element set and nothing in
# maps.py's enemy data specifies an element for generic mage enemies --
# an arbitrary but harmless choice among otherwise-equivalent options,
# unlike the class_growths/class_sprites cases where the choice would
# have affected balance or visual correctness.
_ARCHETYPE_STARTING_WEAPON = {
    "brigand": "iron_axe",
    "archer": "iron_bow",
    "knight": "iron_lance",
    "mage": "fire_tome",
}


def get_starting_weapon(unit_class: str):
    """
    FIXES a genuinely severe, previously-hidden bug: enemies (and bosses)
    spawned with an empty inventory, meaning Unit.weapon was always None
    and combat.py treated them as unarmed -- they could never deal damage
    even once AI turn-execution was wired in. Returns a real items.py
    Weapon object for a known archetype, falling back to IRON_SWORD (the
    same "Swordsman" logic class_sprites.py already uses as its generic
    fallback) for anything unrecognized, so this never returns None.
    """
    import items
    item_id = _ARCHETYPE_STARTING_WEAPON.get(unit_class.lower(), "iron_sword")
    weapon = items.ITEMS.get(item_id)
    if weapon is None:
        weapon = items.IRON_SWORD
    return weapon


# Balance: playtests showed Chapter 1 on Normal cost a casually-played party about
# two of its five units. Allies now start with a bigger HP seed (enemies use 15)
# and a flat +1 to their combat stats. Applied to newly built units only.
ALLY_HP_SEED = 24
ALLY_STAT_BONUS = 1
_BONUS_STATS = ("strength", "magic", "defence", "resistance")


def _starting_hp(char) -> int:
    """
    CharacterRoster has no HP field at all (only strength/magic/skill/
    speed/luck/defence/resistance in starting_stats) — this was true
    before this module existed too; the test suite's own lifecycle test
    hardcodes hp=20 for exactly this reason. Reuses level_scaling.py's
    own scale_enemy_hp() formula (base + level*3.5) instead of inventing
    a second HP formula — same growth curve as enemies, just a higher
    starting seed (18 vs enemies' 15) since player characters are meant
    to be a cut above generic mooks.
    """
    from level_scaling import scale_enemy_hp
    return scale_enemy_hp(ALLY_HP_SEED, char.starting_level)


def build_unit_from_roster(character_id: int, uid: int, x: int, y: int, team: str = "player"):
    """
    Convert a single CharacterRoster entry into a real, spawnable Unit.
    Returns None if the character_id doesn't resolve to anything (mirrors
    items.py's item_id_to_combat_dict()'s None-on-miss convention).
    """
    import character_roster
    import items
    from units import Unit

    char = character_roster.get_character(character_id)
    if char is None:
        return None

    inventory = items.build_starting_inventory(character_id)
    hp = _starting_hp(char)

    return Unit(
        uid=uid, name=char.name, unit_class=char.class_name, team=team,
        x=x, y=y, level=char.starting_level, hp=hp, max_hp=hp,
        inventory=inventory, equipped=0,
        **{k: v + (ALLY_STAT_BONUS if k in _BONUS_STATS else 0) for k, v in char.starting_stats.items()},
    )


def _find_spawn_tiles(chapter_map, origin: tuple, count: int, occupied: set) -> list:
    """
    Find up to `count` walkable, unoccupied tiles near `origin`, expanding
    outward ring by ring. chapter_map.player_spawn (maps.py's data) is a
    single point — there's no multi-tile "deployment zone" concept
    anywhere in this codebase, so this derives one deterministically
    rather than requiring maps.py's format to change.
    """
    ox, oy = origin
    found = []
    tried = set()
    radius = 0
    max_radius = max(chapter_map.width, chapter_map.height)

    while len(found) < count and radius <= max_radius:
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                if max(abs(dx), abs(dy)) != radius:
                    continue  # only the current ring, not the filled square
                x, y = ox + dx, oy + dy
                if (x, y) in tried:
                    continue
                tried.add((x, y))
                if not chapter_map.in_bounds(x, y):
                    continue
                if (x, y) in occupied:
                    continue
                terrain = chapter_map.ter(x, y)
                if terrain is None or not terrain.passable_foot:
                    continue
                found.append((x, y))
                if len(found) >= count:
                    break
            if len(found) >= count:
                break
        radius += 1

    return found


def build_player_units(chapter: int, chapter_map, occupied: Optional[set] = None,
                        squad_size: int = DEFAULT_SQUAD_SIZE,
                        campaign_roster: Optional[dict] = None,
                        permadeath_mode: bool = False) -> list:
    """
    Build the full player-side unit list for a chapter. `chapter_map` is
    the map_engine.ChapterMap the battle is using (for terrain/bounds
    checks) — needs starting_positions["player"] set, which
    build_chapter() already carries over from maps.py's data.

    `occupied` should be the set of (x, y) positions already taken by
    enemy units, so player units don't spawn on top of them.

    `campaign_roster` (FIXED — this parameter didn't exist before):
    optional dict[character_id, Unit], owned and persisted by the caller
    across chapters (e.g. TacticsGame keeps one for the whole campaign,
    never resetting it between start_chapter() calls the way
    self.player_units itself gets reset). Without this, every call built
    a brand new Unit from CharacterRoster's static starting_stats/
    starting_level every single time — meaning every chapter silently
    reset every character's level, exp, and equipment back to their
    Chapter 1 starting values, and permadeath (units.py's chapter_fallen
    field, and combat.py's fix to actually set it on death) had nothing
    to check against, since no Unit object ever survived between chapters
    to carry that field forward.

    `permadeath_mode` (FIXED — this defaulted to always-on with no way to
    turn it off until now, which was itself incomplete: difficulty.py's
    DifficultySettings already has a real permadeath_mode field —
    True only for Lunatic, False for Easy/Normal/Hard — and
    save_state.py's SaveState.chapter_complete() already has real,
    matching "revive fallen units at half HP" logic in its own comment:
    "Optional: permadeath (toggle via settings)". My first pass at this
    fix missed that setting entirely and made permadeath unconditional.
    Callers should pass difficulty.get_settings(game.difficulty).
    permadeath_mode rather than relying on the default):
    when True, anyone with chapter_fallen set is excluded permanently
    (unchanged from before). When False, fallen characters are revived at
    half HP instead — same convention SaveState.chapter_complete() uses —
    and chapter_fallen is cleared so they become deployable again.
    """
    import character_roster

    available = character_roster.get_available_at_chapter(chapter)

    if campaign_roster is None:
        campaign_roster = {}

    for char_id in available:
        if char_id not in campaign_roster:
            new_unit = build_unit_from_roster(char_id, uid=char_id, x=0, y=0, team="player")
            if new_unit is not None:
                campaign_roster[char_id] = new_unit

    revived_ids = set()
    if not permadeath_mode:
        for char_id, unit in campaign_roster.items():
            if unit.chapter_fallen is not None:
                unit.chapter_fallen = None
                unit.is_alive = True
                revived_ids.add(char_id)

    deployable_ids = [
        cid for cid in sorted(available.keys())
        if cid in campaign_roster and campaign_roster[cid].chapter_fallen is None
    ]
    # Lowest character_id first -- see DEFAULT_SQUAD_SIZE's docstring for
    # why this specific ordering, and that it's a placeholder.
    chosen_ids = deployable_ids[:squad_size]

    occupied = set(occupied or set())
    # build_chapter() (map_engine.py) carries maps.py's single player_spawn
    # point over into starting_positions["player"] -- ChapterMap itself
    # (this class) has no player_spawn field of its own.
    spawn_origin = chapter_map.starting_positions.get("player")
    if spawn_origin is None:
        # Stay defensive rather than crash if called with a ChapterMap
        # built some other way, or missing this key.
        spawn_origin = (0, 0)

    positions = _find_spawn_tiles(chapter_map, spawn_origin, len(chosen_ids), occupied)

    units = []
    for i, char_id in enumerate(chosen_ids):
        if i >= len(positions):
            break  # ran out of valid nearby tiles -- fewer units than requested, not a crash
        x, y = positions[i]
        unit = campaign_roster[char_id]
        unit.x, unit.y = x, y
        # FIXED — this unconditional full-HP reset ran for every deployed
        # unit, including ones just revived above at half HP, silently
        # overwriting the revival back to full and erasing the intended
        # distinction between "survived undamaged" and "was wounded, came
        # back weaker" (same convention save_state.py's
        # SaveState.chapter_complete() already uses).
        unit.hp = unit.max_hp // 2 if char_id in revived_ids else unit.max_hp
        unit.moved = unit.attacked = False
        units.append(unit)

    return units
