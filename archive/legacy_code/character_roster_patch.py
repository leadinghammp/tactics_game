"""
character_roster_patch.py - Corrections and additions to character_roster.py

Audit findings this file fixes:
  1. All 15 existing characters used the old class_name strings
     (Swordmaster, Paladin, Archer, Mage, Cleric, Rogue, Knight, Sage).
     Renamed via class_name_migration.py so there's one source of
     truth instead of hand-editing 15 strings.
  2. `family_relationships` existed as a field on CharacterRoster since
     the original file, but every single character had it set to the
     default empty {} — none of the family-tree work already designed
     (Iris/Roland/Victor, Aria/Celeste/Darkwood) had ever been wired
     into actual data. Populated below for the two roster-to-roster
     links that exist; everyone else's family ties are to NPCs outside
     the roster and are documented in story.py instead, not here.
  3. Six new characters added (Percival, Hilde, Ysolde, Osgood, Merrow,
     Bertram) — the ones created to fill the Hammer/Fire/Wind/Water/
     Earth mastery gaps found in the class-system audit. IDs 16-21.
"""

from dataclasses import dataclass, field
from typing import Optional

from character_roster import CharacterRoster  # unchanged base dataclass
from class_name_migration import migrate_class_name


def patch_existing_roster(all_characters: list[CharacterRoster]) -> None:
    """Mutates class_name in place for all 15 existing characters.
    Call once at startup/migration time. Idempotent — safe to call
    on already-migrated data (migrate_class_name is a no-op then)."""
    for char in all_characters:
        char.class_name = migrate_class_name(char.class_name)

    by_name = {c.name: c for c in all_characters}

    # Finding: Victor (12) got Roland Ashgrove killed years before the
    # campaign. Iris (11) is Roland's daughter and doesn't know.
    # Encoded on Iris's side only — Victor's own guilt is a personal
    # secret already covered in story.py, not a "relationship" to Iris
    # from his perspective until/unless the reveal happens.
    if "Iris" in by_name and "Victor" in by_name:
        by_name["Iris"].family_relationships[by_name["Victor"].character_id] = \
            "unknowing_connection: Victor's guilt-driven backstory involves the death of Iris's father, Roland Ashgrove — Iris does not know this yet"

    # Finding: Celeste's (13) Darkwood Incident killed Aria's (3) family.
    # Aria doesn't know Celeste caused it.
    if "Aria" in by_name and "Celeste" in by_name:
        by_name["Aria"].family_relationships[by_name["Celeste"].character_id] = \
            "unknowing_connection: Celeste's magic caused the Darkwood fire that killed Aria's family — Aria does not know this yet"


# ═══════════════════════════════════════════════════════════════════════
# NEW CHARACTERS — fill the Hammer / Fire / Wind / Water / Earth gaps
# ═══════════════════════════════════════════════════════════════════════

PERCIVAL = CharacterRoster(
    character_id=16,
    name="Percival",
    class_name="artificer",
    description="A blacksmith-soldier who forges what the army fights with, and fights with what he forges.",
    background="Apprenticed to a village smith before the war; enlisted with his own hammer rather than wait for a issued weapon.",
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
    class_name="artificer",
    description="A weaponsmith who followed her work to the front line rather than stay behind it.",
    background="Ran her family's forge after her parents passed; closed it to enlist when the war reached her town.",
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
    class_name="thaumaturge",
    description="A Fire specialist already on the Pyromancer path when she enlisted.",
    background="Self-taught elemental scholar; sought out the army specifically to test her fire magic against real stakes.",
    recruitment_chapter=6,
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
    class_name="thaumaturge",
    description="A Wind specialist, quiet and quick, on the Aeromancer path.",
    background="Grew up on the high moors; learned wind magic from necessity long before he learned it from any teacher.",
    recruitment_chapter=6,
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
    class_name="thaumaturge",
    description="A Water specialist on the Hydromancer path.",
    background="Coastal-born; claims the sea taught her magic before anyone with a title did.",
    recruitment_chapter=6,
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
    class_name="thaumaturge",
    description="An Earth specialist on the Geomancer path — steady, patient, hard to rattle.",
    background="Former quarryman; came to magic late in life and treats it with the same care he once gave stonework.",
    recruitment_chapter=6,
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

NEW_CHARACTERS = [PERCIVAL, HILDE, YSOLDE, OSGOOD, MERROW, BERTRAM]
