#!/usr/bin/env python3
"""The blood families (python/campaign/families.py). Run: python3 tests/test_families.py

Relatives share skin, hair and eye colour and a house colour; past that they are individuals, so no two relatives wear
the same outfit in their portraits. Everyone in a family exists, the bios say how they are related, and a personal
style never names a colour (the family gives it).
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "python"))
sys.path.insert(0, os.path.join(HERE, "..", "python", "asset_pipeline"))

from campaign import factions, families, roster  # noqa: E402

COLOURS = re.compile(r"\b(black|white|grey|gray|red|copper|brown|chestnut|blond|blonde|golden|gold|teal|silver|"
                     r"auburn|ginger|dark|fair|pale)\b(?! (circlet|earrings|ring|chain))", re.I)
KIN = re.compile(r"(brother|sister|cousin|nephew|niece|aunt|uncle|son|daughter|marriage)", re.I)


def everyone():
    return {c.key: c for c in roster.CHARACTERS} | {k: None for k in factions.BOSSES}


def words(text):
    return set(re.findall(r"[a-z]+", text.lower())) - {"a", "an", "the", "and", "with", "of", "over", "in", "to"}


def test_members_exist_once():
    people, seen = everyone(), set()
    for fid, f in families.FAMILIES.items():
        for k in list(f.members) + list(f.by_marriage):
            assert k in people, (fid, k)
            assert k not in seen, k
            seen.add(k)


def test_houses_match_the_roster():
    """Every member of a house in the roster is in that family, with the lord's art first."""
    for c in roster.CHARACTERS:
        if c.house:
            assert c.key in families.FAMILIES[c.house].members, (c.house, c.key)
    for fid, f in families.FAMILIES.items():
        first = [k for k, style in f.members.items() if not style]
        assert first, f"{fid}: no member's art came first"


def test_bios_name_the_relation():
    """Each relative past the first is tied to the family in some bio."""
    people = everyone()
    for fid, f in families.FAMILIES.items():
        for k, style in list(f.members.items()) + [(k, "x") for k in f.by_marriage]:
            c = people[k]
            if style and c is not None:
                assert KIN.search(c.bio), (fid, k, c.bio)


def test_styles_name_no_colour():
    for fid, f in families.FAMILIES.items():
        for k, style in f.members.items():
            assert not COLOURS.search(style), (fid, k, style)


def test_relatives_dress_differently():
    """Portrait outfits of two relatives share at most half their words."""
    import portrait_people as pp
    ps = pp.people()
    for fid, f in families.FAMILIES.items():
        ks = [k for k in f.members if k in ps]
        for i, a in enumerate(ks):
            for b in ks[i + 1:]:
                oa = pp.OWN[a][0] if a in pp.OWN else ps[a]["outfit"]
                ob = pp.OWN[b][0] if b in pp.OWN else ps[b]["outfit"]
                wa, wb = words(oa), words(ob)
                share = len(wa & wb) / max(1, min(len(wa), len(wb)))
                assert share <= 0.5, (fid, a, b, round(share, 2), oa, ob)


def test_faces_follow_the_family():
    for fid, f in families.FAMILIES.items():
        for k, style in f.members.items():
            face = families.portrait_face(k)
            if style:
                assert f.hair in face and f.eyes in face and f.skin in face, (k, face)
            else:
                assert face is None, k
    assert families.portrait_face("dovid") is None
    assert families.family_of("wynn")[0] == "merrin" and families.portrait_face("wynn") is None


if __name__ == "__main__":
    n = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            n += 1
            print("ok", name)
    print(n, "ok")
