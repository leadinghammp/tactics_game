"""
character_roster.py - Complete playable character definitions

Contains 21 playable characters (15 original + 6 added to fill weapon/
magic mastery gaps) with starting class, stats, equipment, and
recruitment details. Serves as source of truth for unit data.

CORRECTED VERSION — supersedes the original character_roster.py:
  - All 15 original characters' class_name migrated to the new
    historical class names (Cavalier, Templar, Yeoman, Thaumaturge,
    Chaplain, Footpad, Man-at-Arms, Savant).
  - family_relationships populated for Iris/Victor and Aria/Celeste —
    both existed as an empty {} in every character since the original
    file was written; the family-tree design was never actually wired
    into data until now.
  - Added Percival, Hilde, Ysolde, Osgood, Merrow, Bertram (IDs 16-21).
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class CharacterRoster:
    """Complete character definition"""
    character_id: int
    name: str
    class_name: str
    description: str
    background: str
    recruitment_chapter: int
    starting_level: int
    starting_stats: dict  # {"strength": 12, "magic": 8, ...}
    starting_equipment: dict  # {"weapon": "iron_sword", "armor": "leather_armor"}
    starting_items: list[str]
    portrait_path: str
    unique_ability: Optional[str] = None
    family_relationships: dict = field(default_factory=dict)  # {character_id: "sibling", ...}


# ═══════════════════════════════════════════════════════════════════════════
# TIER 1: Starting Unit (Available from Chapter 1)
# ═══════════════════════════════════════════════════════════════════════════

ELENA = CharacterRoster(
    character_id=1,
    name="Elena",
    class_name="Cavalier",
    description="Quick with a sword and quicker to take charge. She means to keep her home standing.",
    background="A minor lord's daughter who has trained with a blade since she was small.",
    recruitment_chapter=1,
    starting_level=1,
    starting_stats={
        "strength": 8,
        "magic": 3,
        "skill": 7,
        "speed": 7,
        "luck": 6,
        "defence": 6,
        "resistance": 4,
    },
    starting_equipment={
        "weapon": "iron_sword",
        "armor": "leather_armor",
    },
    starting_items=["potion"],
    portrait_path="assets/portraits/elena_portraits.png",
    unique_ability="leadership",  # +1 to all ally stats when adjacent
)

MARCUS = CharacterRoster(
    character_id=2,
    name="Marcus",
    class_name="Templar",
    description="An old knight who does not give ground. He looks out for anyone younger than himself, which is most of the company.",
    background="Fifteen years a knight and a soldier all his life. The young ones tend to gather round him.",
    recruitment_chapter=1,
    starting_level=2,
    starting_stats={
        "strength": 10,
        "magic": 2,
        "skill": 6,
        "speed": 5,
        "luck": 4,
        "defence": 9,
        "resistance": 3,
    },
    starting_equipment={
        "weapon": "iron_lance",
        "armor": "steel_armor",
    },
    starting_items=["potion", "vulnerary"],
    portrait_path="assets/portraits/marcus_portraits.png",
)

ARIA = CharacterRoster(
    character_id=3,
    name="Aria",
    class_name="Yeoman",
    description="A fine shot with a past she does not talk about. She would rather work alone.",
    background="Raised in the forest, where she hunted to eat long before the war came.",
    recruitment_chapter=1,
    starting_level=1,
    starting_stats={
        "strength": 6,
        "magic": 2,
        "skill": 9,
        "speed": 8,
        "luck": 7,
        "defence": 4,
        "resistance": 3,
    },
    starting_equipment={
        "weapon": "iron_bow",
        "armor": "leather_armor",
    },
    starting_items=["potion"],
    portrait_path="assets/portraits/aria_portraits.png",
    # Celeste's magic caused the Darkwood fire that killed Aria's
    # family (Wren, Tamsin, and Finn Larkspur). Aria does not know
    # this. Populated here rather than left as an empty {}.
    family_relationships={
        13: "unknowing_connection: Celeste's magic caused the Darkwood fire that killed Aria's family — Aria does not know this yet",
    },
)

THERON = CharacterRoster(
    character_id=4,
    name="Theron",
    class_name="Thaumaturge",
    description="A gifted mage who wants to understand everything and thinks three moves ahead.",
    background="He studied magic at the academy and fled when the war began.",
    recruitment_chapter=1,
    starting_level=1,
    starting_stats={
        "strength": 3,
        "magic": 9,
        "skill": 5,
        "speed": 6,
        "luck": 5,
        "defence": 3,
        "resistance": 7,
    },
    starting_equipment={
        "weapon": "fire_tome",
        "armor": "robes",
    },
    starting_items=["potion"],
    portrait_path="assets/portraits/theron_portraits.png",
    unique_ability="spell_affinity",  # Magic damage +10%
)

LYRA = CharacterRoster(
    character_id=5,
    name="Lyra",
    class_name="Chaplain",
    description="A healer of strong faith. She will see to your wounds before she looks at her own.",
    background="A priestess of the church who believes she was born to heal.",
    recruitment_chapter=1,
    starting_level=1,
    starting_stats={
        "strength": 3,
        "magic": 8,
        "skill": 4,
        "speed": 5,
        "luck": 8,
        "defence": 4,
        "resistance": 8,
    },
    starting_equipment={
        "weapon": "heal_staff",
        "armor": "robes",
    },
    starting_items=["potion"],
    portrait_path="assets/portraits/lyra_portraits.png",
)

# ═══════════════════════════════════════════════════════════════════════════
# TIER 2: Early Recruits (Available Chapters 2-3)
# ═══════════════════════════════════════════════════════════════════════════

KAEL = CharacterRoster(
    character_id=6,
    name="Kael",
    class_name="Footpad",
    description="Light on his feet and sharp of tongue. He trusts nobody who gives orders.",
    background="A street thief who joined the army one step ahead of the law.",
    recruitment_chapter=2,
    starting_level=2,
    starting_stats={
        "strength": 5,
        "magic": 2,
        "skill": 10,
        "speed": 10,
        "luck": 5,
        "defence": 3,
        "resistance": 2,
    },
    starting_equipment={
        "weapon": "iron_dagger",
        "armor": "leather_armor",
    },
    starting_items=["potion"],
    portrait_path="assets/portraits/kael_portraits.png",
    unique_ability="steal",  # Can steal items from enemies
)

GARRETT = CharacterRoster(
    character_id=7,
    name="Garrett",
    class_name="Man-at-Arms",
    description="A steady, disciplined soldier who holds to his principles and takes honor seriously.",
    background="Born to a noble house. He joined the army because he believed it was his duty.",
    recruitment_chapter=2,
    starting_level=2,
    starting_stats={
        "strength": 9,
        "magic": 1,
        "skill": 5,
        "speed": 4,
        "luck": 5,
        "defence": 10,
        "resistance": 2,
    },
    starting_equipment={
        "weapon": "iron_axe",
        "armor": "steel_armor",
    },
    starting_items=["potion"],
    portrait_path="assets/portraits/garrett_portraits.png",
)

SYLVIE = CharacterRoster(
    character_id=8,
    name="Sylvie",
    class_name="Savant",
    description="An old mage, patient and shrewd, who ends up teaching whoever sits near her.",
    background="A teacher who came out of retirement to help defend the kingdom.",
    recruitment_chapter=3,
    starting_level=3,
    starting_stats={
        "strength": 3,
        "magic": 10,
        "skill": 7,
        "speed": 4,
        "luck": 6,
        "defence": 2,
        "resistance": 10,
    },
    starting_equipment={
        "weapon": "fire_tome",
        "armor": "robes",
    },
    starting_items=["potion", "elixir"],
    portrait_path="assets/portraits/sylvie_portraits.png",
    unique_ability="fortify",  # Heal all adjacent allies
)

# ═══════════════════════════════════════════════════════════════════════════
# TIER 3: Mid-Game Recruits (Chapters 3-4)
# ═══════════════════════════════════════════════════════════════════════════

VERA = CharacterRoster(
    character_id=9,
    name="Vera",
    class_name="Templar",
    description="Once a rival, now an ally. Proud to a fault, but honorable when it counts.",
    background="She was an enemy knight until she learned the truth and crossed over.",
    recruitment_chapter=3,
    starting_level=3,
    starting_stats={
        "strength": 10,
        "magic": 3,
        "skill": 7,
        "speed": 6,
        "luck": 5,
        "defence": 9,
        "resistance": 4,
    },
    starting_equipment={
        "weapon": "iron_lance",
        "armor": "steel_armor",
    },
    starting_items=["potion"],
    portrait_path="assets/portraits/vera_portraits.png",
)

COLE = CharacterRoster(
    character_id=10,
    name="Cole",
    class_name="Yeoman",
    description="A cheerful archer who rarely misses and is never far from a grin.",
    background="He made his living as a hunting guide. Young, but a natural.",
    recruitment_chapter=4,
    starting_level=3,
    starting_stats={
        "strength": 7,
        "magic": 2,
        "skill": 10,
        "speed": 8,
        "luck": 8,
        "defence": 5,
        "resistance": 3,
    },
    starting_equipment={
        "weapon": "iron_bow",
        "armor": "leather_armor",
    },
    starting_items=["potion"],
    portrait_path="assets/portraits/cole_portraits.png",
    unique_ability="piercing_shot",  # Arrow ignores some defense
    family_relationships={
        15: "unknowing_connection: Senna is Cole's younger sister, missing since "
            "childhood and now operating under an assumed identity — Cole does "
            "not recognize her yet",
    },
)

IRIS = CharacterRoster(
    character_id=11,
    name="Iris",
    class_name="Chaplain",
    description="A young healer who is stronger than she knows.",
    background="An apprentice priest who has seen little of the world and is set on helping anyway.",
    recruitment_chapter=4,
    starting_level=2,
    starting_stats={
        "strength": 2,
        "magic": 7,
        "skill": 5,
        "speed": 6,
        "luck": 6,
        "defence": 3,
        "resistance": 9,
    },
    starting_equipment={
        "weapon": "heal_staff",
        "armor": "robes",
    },
    starting_items=["potion"],
    portrait_path="assets/portraits/iris_portraits.png",
    # Iris is the daughter of Roland Ashgrove, a soldier who died years
    # ago under Victor's command — Victor's defining guilt. Iris does
    # not know this. Populated here rather than left as an empty {}.
    family_relationships={
        12: "unknowing_connection: Victor's guilt-driven backstory involves the death of Iris's father, Roland Ashgrove — Iris does not know this yet",
    },
)

# ═══════════════════════════════════════════════════════════════════════════
# TIER 4: Late-Game Recruits (Chapter 5+)
# ═══════════════════════════════════════════════════════════════════════════

VICTOR = CharacterRoster(
    character_id=12,
    name="Victor",
    class_name="Cavalier",
    description="A warrior people tell stories about. He says little and hits very hard.",
    background="He served the kingdom once, then vanished for years. He has come back now that it needs him.",
    recruitment_chapter=5,
    starting_level=5,
    starting_stats={
        "strength": 12,
        "magic": 5,
        "skill": 10,
        "speed": 9,
        "luck": 7,
        "defence": 8,
        "resistance": 6,
    },
    starting_equipment={
        "weapon": "steel_sword",
        "armor": "steel_armor",
    },
    starting_items=["vulnerary", "elixir"],
    portrait_path="assets/portraits/victor_portraits.png",
    unique_ability="blade_master",  # All sword attacks have +15% crit
    family_relationships={
        11: "unknowing_connection: Victor's guilt-driven backstory involves the "
            "death of Iris's father, Roland Ashgrove — Iris does not know this "
            "yet. Reciprocal of Iris's entry (character_id=11).",
    },
)

CELESTE = CharacterRoster(
    character_id=13,
    name="Celeste",
    class_name="Savant",
    description="A wind mage carrying an old grief. She hopes this war will let her make up for something.",
    background="Something she did long ago still haunts her, and she is trying to set it right.",
    recruitment_chapter=5,
    starting_level=4,
    starting_stats={
        "strength": 2,
        "magic": 11,
        "skill": 6,
        "speed": 7,
        "luck": 4,
        "defence": 2,
        "resistance": 9,
    },
    starting_equipment={
        "weapon": "wind_tome",
        "armor": "robes",
    },
    starting_items=["potion", "elixir"],
    portrait_path="assets/portraits/celeste_portraits.png",
    unique_ability="wind_burst",  # Wind spells hit multiple enemies
    family_relationships={
        3: "unknowing_connection: Celeste's magic caused the Darkwood fire that "
           "killed Aria's family — Celeste carries this guilt but Aria does not "
           "yet know Celeste was responsible. Reciprocal of Aria's entry "
           "(character_id=3).",
    },
)

DIMITRI = CharacterRoster(
    character_id=14,
    name="Dimitri",
    class_name="Man-at-Arms",
    description="A huge knight who turns out to be gentle. People follow him without being asked.",
    background="A noble commander sworn to protect the realm.",
    recruitment_chapter=4,  # FIXED — was 5, contradicting world_lore.py's
                            # GAME_TIMELINE ("Chapter 4: ... Dimitri joins")
    starting_level=4,
    starting_stats={
        "strength": 11,
        "magic": 2,
        "skill": 6,
        "speed": 5,
        "luck": 6,
        "defence": 11,
        "resistance": 3,
    },
    starting_equipment={
        "weapon": "steel_axe",
        "armor": "steel_armor",
    },
    starting_items=["potion"],
    portrait_path="assets/portraits/dimitri_portraits.png",
)

SENNA = CharacterRoster(
    character_id=15,
    name="Senna",
    class_name="Footpad",
    description="Nobody is sure whose side she is on. She is very good at whatever it is she does.",
    background="A spy for someone she will not name, for reasons she keeps to herself.",
    recruitment_chapter=5,
    starting_level=4,
    starting_stats={
        "strength": 6,
        "magic": 3,
        "skill": 11,
        "speed": 11,
        "luck": 6,
        "defence": 4,
        "resistance": 3,
    },
    starting_equipment={
        "weapon": "iron_dagger",
        "armor": "leather_armor",
    },
    starting_items=["potion"],
    portrait_path="assets/portraits/senna_portraits.png",
    unique_ability="assassinate",  # Attacks from behind deal double damage
    family_relationships={
        10: "unknowing_connection: Cole is Senna's older brother — she recognizes "
            "him but has not yet revealed her identity due to her assumed cover. "
            "Reciprocal of Cole's entry (character_id=10).",
    },
)

# ═══════════════════════════════════════════════════════════════════════════
# ROSTER DATABASE
# ═══════════════════════════════════════════════════════════════════════════

# ═══════════════════════════════════════════════════════════════════════════
# TIER 5: New Recruits — fill the Hammer/Fire/Wind/Water/Earth mastery gaps
# found in the class-system audit. IDs 16-21.
# ═══════════════════════════════════════════════════════════════════════════

PERCIVAL = CharacterRoster(
    character_id=16,
    name="Percival",
    class_name="Artificer",
    description="A smith turned soldier who forges what the army fights with and fights with what he forges.",
    background="He was apprenticed to a village smith before the war, and enlisted with his own hammer instead of waiting for an issued weapon.",
    recruitment_chapter=4,
    starting_level=3,
    starting_stats={
        "strength": 12,
        "magic": 1,
        "skill": 5,
        "speed": 4,
        "luck": 5,
        "defence": 9,
        "resistance": 3,
    },
    starting_equipment={
        "weapon": "iron_warhammer",
        "armor": "steel_armor",
    },
    starting_items=["potion"],
    portrait_path="assets/portraits/percival_portraits.png",
    unique_ability="forge_mend",
)

HILDE = CharacterRoster(
    character_id=17,
    name="Hilde",
    class_name="Artificer",
    description="A weaponsmith who followed her work to the front instead of waiting behind it.",
    background="She ran the family forge after her parents died, and shut it to enlist when the war reached her town.",
    recruitment_chapter=4,
    starting_level=3,
    starting_stats={
        "strength": 11,
        "magic": 2,
        "skill": 6,
        "speed": 5,
        "luck": 6,
        "defence": 8,
        "resistance": 3,
    },
    starting_equipment={
        "weapon": "iron_warhammer",
        "armor": "leather_armor",
    },
    starting_items=["potion"],
    portrait_path="assets/portraits/hilde_portraits.png",
)

YSOLDE = CharacterRoster(
    character_id=18,
    name="Ysolde",
    class_name="Thaumaturge",
    description="A fire mage who was already well along the Pyromancer's path when she enlisted.",
    background="A self-taught student of the elements. She joined the army to find out what her fire could do when it mattered.",
    # FIXED (Gap #13 finding): was recruitment_chapter=6, unreachable in the
    # locked 5-chapter campaign. Paired with Osgood into Chapter 4 alongside
    # Percival/Hilde (the other two of the "six new characters"), splitting
    # the remaining pair (Merrow/Bertram) into Chapter 5 rather than dumping
    # all four into one chapter. See GAME_DESIGN_DECISIONS.md "Known Data &
    # Balance Issues" for the original finding.
    recruitment_chapter=4,
    starting_level=4,
    starting_stats={
        "strength": 3,
        "magic": 12,
        "skill": 5,
        "speed": 6,
        "luck": 5,
        "defence": 3,
        "resistance": 6,
    },
    starting_equipment={
        "weapon": "fire_tome",
        "armor": "robes",
    },
    starting_items=["potion"],
    portrait_path="assets/portraits/ysolde_portraits.png",
    unique_ability="pyromancer_affinity",
)

OSGOOD = CharacterRoster(
    character_id=19,
    name="Osgood",
    class_name="Thaumaturge",
    description="A quiet, quick wind mage on the Aeromancer's path.",
    background="He grew up on the high moors and learned wind magic because he had to, long before anyone taught him.",
    # FIXED (Gap #13 finding): was recruitment_chapter=6, unreachable. See
    # Ysolde's comment above for the reasoning behind Chapter 4.
    recruitment_chapter=4,
    starting_level=4,
    starting_stats={
        "strength": 4,
        "magic": 11,
        "skill": 7,
        "speed": 9,
        "luck": 5,
        "defence": 3,
        "resistance": 5,
    },
    starting_equipment={
        "weapon": "wind_tome",
        "armor": "robes",
    },
    starting_items=["potion"],
    portrait_path="assets/portraits/osgood_portraits.png",
    unique_ability="aeromancer_affinity",
)

MERROW = CharacterRoster(
    character_id=20,
    name="Merrow",
    class_name="Thaumaturge",
    description="A water mage on the Hydromancer's path.",
    background="Born on the coast. She says the sea taught her magic before anyone with a title did.",
    # FIXED (Gap #13 finding): was recruitment_chapter=6, unreachable.
    # Paired with Bertram into Chapter 5. See Ysolde's comment above.
    recruitment_chapter=5,
    starting_level=4,
    starting_stats={
        "strength": 4,
        "magic": 11,
        "skill": 6,
        "speed": 7,
        "luck": 6,
        "defence": 4,
        "resistance": 6,
    },
    starting_equipment={
        "weapon": "water_tome",
        "armor": "robes",
    },
    starting_items=["potion"],
    portrait_path="assets/portraits/merrow_portraits.png",
    unique_ability="hydromancer_affinity",
)

BERTRAM = CharacterRoster(
    character_id=21,
    name="Bertram",
    class_name="Thaumaturge",
    description="An earth mage on the Geomancer's path: steady, patient and hard to rattle.",
    background="A former quarryman who came to magic late and treats it as carefully as he once treated stone.",
    # FIXED (Gap #13 finding): was recruitment_chapter=6, unreachable. See
    # Ysolde's comment above for the reasoning behind Chapter 5.
    recruitment_chapter=5,
    starting_level=4,
    starting_stats={
        "strength": 6,
        "magic": 10,
        "skill": 4,
        "speed": 4,
        "luck": 5,
        "defence": 6,
        "resistance": 6,
    },
    starting_equipment={
        "weapon": "earth_tome",
        "armor": "robes",
    },
    starting_items=["potion"],
    portrait_path="assets/portraits/bertram_portraits.png",
    unique_ability="geomancer_affinity",
)


CHARACTER_ROSTER = {
    1: ELENA,
    2: MARCUS,
    3: ARIA,
    4: THERON,
    5: LYRA,
    6: KAEL,
    7: GARRETT,
    8: SYLVIE,
    9: VERA,
    10: COLE,
    11: IRIS,
    12: VICTOR,
    13: CELESTE,
    14: DIMITRI,
    15: SENNA,
    16: PERCIVAL,
    17: HILDE,
    18: YSOLDE,
    19: OSGOOD,
    20: MERROW,
    21: BERTRAM,
}


def get_character(character_id: int) -> Optional[CharacterRoster]:
    """Get character definition by ID"""
    return CHARACTER_ROSTER.get(character_id)


def get_starting_roster() -> dict[int, CharacterRoster]:
    """Get characters available at Chapter 1"""
    return {
        cid: char for cid, char in CHARACTER_ROSTER.items()
        if char.recruitment_chapter == 1
    }


def get_available_at_chapter(chapter: int) -> dict[int, CharacterRoster]:
    """Get characters available at or before given chapter"""
    return {
        cid: char for cid, char in CHARACTER_ROSTER.items()
        if char.recruitment_chapter <= chapter
    }


def get_character_names() -> dict[int, str]:
    """Get mapping of character IDs to names"""
    return {cid: char.name for cid, char in CHARACTER_ROSTER.items()}


def get_promotion_tree(character_id: int):
    """NEW — get a character's full 13-class promotion tree (their base
    class plus all 12 downstream promotions) from class_tree.py.
    Previously there was no link at all between a roster character and
    the 120-class promotion tree, which existed only as design
    markdown until class_tree.py was implemented."""
    import class_tree
    char = get_character(character_id)
    if char is None:
        return []
    return class_tree.get_classes_for_character(char.name)


# ═══════════════════════════════════════════════════════════════════════════
# FAMILY RELATIONSHIPS — Helpers & Validation
# ═══════════════════════════════════════════════════════════════════════════
# See markdown/FAMILY_RELATIONSHIPS_GUIDE.md for the full format spec,
# design rationale, and contributor walkthrough. Summary:
#
#   family_relationships: dict[int, str]
#       Key   = related character's roster ID (int)
#       Value = free-text description. By convention, descriptions that
#               represent a plot secret start with "unknowing_connection: "
#               (neither/one character is aware of the link yet); once a
#               story beat reveals it, the description can be updated to
#               start with "known_connection: " instead.
#
#   Bidirectionality: every entry should have a reciprocal entry on the
#   related character (A -> {B: ...} implies B -> {A: ...}). The text on
#   each side may differ (e.g. one character already suspects the truth,
#   the other has no idea) but the *link* must exist on both sides so
#   nothing is discoverable from only one direction.
#
#   Off-roster relatives (e.g. Garrett's uncle Corwin, a Chapter 3 NPC who
#   is not a playable character) cannot be represented here since keys are
#   roster character_ids. Document those in the character's `background`
#   field and in story.py instead — see the guide for the full convention.
# ═══════════════════════════════════════════════════════════════════════════

def get_family_connections(character_id: int) -> list[dict]:
    """
    Resolve a character's family_relationships into a list of readable
    connection records (with names filled in, not just IDs).

    Args:
        character_id: Roster ID of the character to look up

    Returns:
        List of dicts, one per connection:
            {
                "related_id": int,
                "related_name": str,
                "description": str,
                "revealed": bool,   # True if description starts with "known_connection:"
            }
        Empty list if character not found or has no family_relationships.

    Example:
        >>> get_family_connections(3)  # Aria
        [{'related_id': 13, 'related_name': 'Celeste',
          'description': "unknowing_connection: Celeste's magic caused...",
          'revealed': False}]
    """
    char = get_character(character_id)
    if char is None or not char.family_relationships:
        return []

    connections = []
    for related_id, description in char.family_relationships.items():
        related_char = get_character(related_id)
        connections.append({
            "related_id": related_id,
            "related_name": related_char.name if related_char else f"<unknown id {related_id}>",
            "description": description,
            "revealed": description.startswith("known_connection:"),
        })
    return connections


def validate_family_relationships() -> list[str]:
    """
    Validate the entire roster's family_relationships for common errors.

    Checks performed:
        1. Bidirectionality — if A references B, B must reference A back.
        2. No dangling references — every related_id must exist in the roster.
        3. No self-references — a character cannot list itself.
        4. Convention compliance — description should start with
           "unknowing_connection:" or "known_connection:" (warning only,
           not a hard failure, since free text is still permitted).

    Returns:
        List of human-readable error/warning strings. Empty list means
        the roster's family data is fully consistent.

    Example:
        >>> errors = validate_family_relationships()
        >>> if errors:
        ...     for e in errors:
        ...         print(f"⚠️  {e}")
        ... else:
        ...     print("✅ Family relationships are consistent")
    """
    issues: list[str] = []
    known_prefixes = ("unknowing_connection:", "known_connection:")

    for char_id, char in CHARACTER_ROSTER.items():
        for related_id, description in char.family_relationships.items():

            # Check 3: no self-references
            if related_id == char_id:
                issues.append(
                    f"{char.name} (id={char_id}) has a family_relationships "
                    f"entry pointing to itself"
                )
                continue

            # Check 2: no dangling references
            related_char = get_character(related_id)
            if related_char is None:
                issues.append(
                    f"{char.name} (id={char_id}) references nonexistent "
                    f"character id={related_id} in family_relationships"
                )
                continue

            # Check 1: bidirectionality
            if char_id not in related_char.family_relationships:
                issues.append(
                    f"{char.name} (id={char_id}) -> {related_char.name} "
                    f"(id={related_id}) is one-directional: {related_char.name} "
                    f"has no reciprocal entry back to {char.name}"
                )

            # Check 4: naming convention (warning-level, non-fatal)
            if not description.startswith(known_prefixes):
                issues.append(
                    f"{char.name} (id={char_id}) -> {related_char.name}: "
                    f"description does not start with 'unknowing_connection:' "
                    f"or 'known_connection:' (convention warning, not an error)"
                )

    return issues


def get_all_family_threads() -> dict[tuple[int, int], dict]:
    """
    Get all unique family relationship pairs in the roster (deduplicated,
    so a bidirectional A<->B link appears once, not twice).

    Returns:
        Dict keyed by (lower_id, higher_id) tuple, valued with a summary:
            {
                "characters": (name_a, name_b),
                "description_a_to_b": str,
                "description_b_to_a": str | None,  # None if not yet reciprocal
                "revealed": bool,
            }

    Example:
        >>> threads = get_all_family_threads()
        >>> for (id_a, id_b), info in threads.items():
        ...     print(f"{info['characters']}: revealed={info['revealed']}")
    """
    threads: dict[tuple[int, int], dict] = {}

    for char_id, char in CHARACTER_ROSTER.items():
        for related_id, description in char.family_relationships.items():
            key = (min(char_id, related_id), max(char_id, related_id))
            related_char = get_character(related_id)
            related_name = related_char.name if related_char else f"<unknown {related_id}>"

            if key not in threads:
                threads[key] = {
                    "characters": (char.name, related_name) if char_id < related_id
                                  else (related_name, char.name),
                    "description_a_to_b": None,
                    "description_b_to_a": None,
                    "revealed": False,
                }

            if char_id == key[0]:
                threads[key]["description_a_to_b"] = description
            else:
                threads[key]["description_b_to_a"] = description

            if description.startswith("known_connection:"):
                threads[key]["revealed"] = True

    return threads

