"""
class_name_migration.py - Old class_name string -> new historical name

Every file that stored a class as a plain string (character_roster.py,
skills.py's class_required, save files) used the ORIGINAL 8 names.
Design has since renamed all 8 base classes to historical/Victorian
titles blended with D&D terms, and added a 9th (Artificer, for Hammer,
which had no base class at all before).

This is the single mapping everything else should import, so the
rename never drifts between files again.
"""

OLD_TO_NEW_CLASS_NAME = {
    "swordmaster": "cavalier",
    "paladin": "templar",
    "archer": "yeoman",
    "mage": "thaumaturge",
    "cleric": "chaplain",
    "rogue": "footpad",
    "knight": "man_at_arms",
    "sage": "savant",
    # "artificer" has no old name — it's new, filling the Hammer gap.
}

NEW_TO_DISPLAY_NAME = {
    "cavalier": "Cavalier",
    "templar": "Templar",
    "yeoman": "Yeoman",
    "thaumaturge": "Thaumaturge",
    "chaplain": "Chaplain",
    "footpad": "Footpad",
    "man_at_arms": "Man-at-Arms",
    "savant": "Savant",
    "artificer": "Artificer",
}


def migrate_class_name(old_name: str) -> str:
    """Case-insensitive lookup with a safe fallback (returns the input
    unchanged if it's not a recognized old name, so this can be run
    against already-migrated data without corrupting it)."""
    return OLD_TO_NEW_CLASS_NAME.get(old_name.lower(), old_name.lower())
