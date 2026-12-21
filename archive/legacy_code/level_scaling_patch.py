"""
level_scaling_patch.py - Corrections to level_scaling.py

Audit finding: the Chapter 1 boss was named "Captain Marcus of Ashford"
— identical first name to the permanent ally Marcus (Paladin/Templar).
Confirmed as a real collision in the original class/character audit.
Renamed to Captain Renner.
"""

BOSS_NAME_PATCH = {
    "Captain Marcus of Ashford": "Captain Renner of Ashford",
}
