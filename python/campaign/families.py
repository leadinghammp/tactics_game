"""The blood families of the cast, and what each family shares.

The game leans on its royal and noble houses, so relatives look related: the same skin, hair colour and eye colour, and
the house colour somewhere in what they wear. Past that they are individuals: their own cut of clothes, armour,
jewellery, hair style and face. Two relatives never wear the same outfit.

The traits are read off the art that came first, the lords' portraits (godot/portraits/<lord>.png), so later art
follows them. `members` maps each relative to their own hair style and face ("" where the art came first); the
colour words come from the family, so a style never names a colour. Members by marriage (`by_marriage`) share
nothing but the house.
python/asset_pipeline/portrait_people.py builds relatives' portrait faces from this table; tests/test_families.py
checks it against the roster, the bios and paint_people's outfits.
"""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Family:
    name: str
    skin: str               # portrait wording
    skin_key: str           # paint_people / cast2 skin family
    hair: str               # the colour, worded for a prompt
    hair_tone: str          # cast2.figure.tones family for the colour guide
    eyes: str
    accent: str             # the house colour: each member wears it somewhere, each in their own way
    members: dict = field(default_factory=dict)
    by_marriage: tuple = ()


FAMILIES = {
    "arden": Family("House Arden (the crown)", "fair", "skin_fair", "golden-brown", "brass", "green", "navy blue",
                    {"leif": "", "aurelie": "long wavy hair with a thin gold circlet, a soft oval face"}),
    "ashford": Family("House Ashford", "fair", "skin_fair", "copper red", "ember", "grey", "rust and crimson",
                      {"brisa": "", "tjalda": "hair in a long braid, a long jaw"}),
    "corve": Family("House Corve", "deep brown", "skin_deep", "black", "charcoal", "dark brown", "royal blue",
                    {"darius": "", "radmila": "short tight curls, a wide face, a gap-toothed grin"}),
    "ivel": Family("House Ivel", "dark brown", "skin_dark", "white", "grey", "pale cyan", "plum",
                   {"soraya": "", "darab": "short cropped hair and a neat close beard, a long narrow face"}),
    "meridan": Family("House Meridan", "deep brown", "skin_deep", "black", "charcoal", "dark brown", "crimson",
                      {"kaida": "", "rosalia": "hair under a crimson scarf, gold earrings, a sharp narrow face"}),
    "merrin": Family("House Merrin", "fair", "skin_fair", "chestnut brown", "umber", "blue-grey", "slate",
                     {"varek": "", "edith": "hair in two short plaits, freckles, a small quick face"},
                     by_marriage=("wynn",)),
    "quenby": Family("House Quenby", "warm brown", "skin_deep", "teal", "teal", "pale grey", "teal and jade",
                     {"ilsa": "", "bertrande": "hair greying at the temples in a bun under a lace cap, laugh lines, "
                                             "a round motherly face"}),
    "voss": Family("the Voss household", "fair", "skin_fair", "black, silvering with age", "charcoal", "grey",
                   "forest green", {"perpetua_voss": "", "aurel": ""}),
    "farkas": Family("the Farkas family of Wend", "tan", "tan", "black", "charcoal", "dark", "blue",
                     {"bence": "", "ildi": ""}),
}


def family_of(key: str):
    """-> (family id, Family) for a blood relative or one married in, else (None, None)"""
    for fid, f in FAMILIES.items():
        if key in f.members or key in f.by_marriage:
            return fid, f
    return None, None


def portrait_face(key: str):
    """The face words for a relative whose portrait follows the family, or None (no family, by marriage, or the art
    came first)."""
    fid, f = family_of(key)
    if not f or not f.members.get(key):
        return None
    return f"{f.skin} skin, {f.eyes} eyes, {f.hair} {f.members[key]}"
