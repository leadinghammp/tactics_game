#!/usr/bin/env python3
"""Every player character into every class of the tree (CampaignState.reclass). Run: python3 tests/test_reclass.py [dump.json]

For each of the 60 x 120 pairs: valid stats, a weapon in hand the class can use, and a battle unit dressed from the
line's base class with the class's move, riding and growth. A full cycle through all classes brings the stats back.
With a file name it writes {key: {cls: {stats, hand}}} for godot/tests/reclass_test.gd --python=FILE to compare.
Classes go in sorted order on both sides, so the weapons handed out pile up in the same order.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "python"))

from campaign import class_book, classes, gear, roster, skill_rules  # noqa: E402
from campaign.battle import Battle  # noqa: E402
from campaign.state import CARRY, CampaignState  # noqa: E402

KEYS = ("hp", "str", "mag", "skl", "spd", "lck", "def", "res")


def army():
    st = CampaignState.new("normal", 1)
    st.chapter = 28
    for c in roster.CHARACTERS:
        st._add(c.key, 28, announce=False)
    return st


def test_every_character_into_every_class(dump=None):
    st = army()
    b = Battle(st, 28)
    book = skill_rules.book()
    bad, out = [], {}
    for c in roster.CHARACTERS:
        key = c.key
        first = (st.members[key].cls, dict(st.members[key].stats))
        out[key] = {}
        for cls in sorted(book):
            k = book[cls]
            tag = f"{key} as {cls}"
            if not st.reclass(key, cls):
                bad.append(tag + ": refused")
                continue
            m = st.members[key]
            if any(v < (1 if s == "hp" else 0) for s, v in m.stats.items()):
                bad.append(f"{tag}: stats {m.stats}")
            hand = gear.combat_dict(m.inventory[0]) or {}
            if not (hand.get("type") and class_book.kind_of(hand) in k["weapons"]):
                bad.append(f"{tag}: holds {m.inventory[0]}")
            u = b.player_unit(key, 0, 0)
            base = classes.PLAYER[k["line"]]
            if u.unit_class != base.name.lower():
                bad.append(f"{tag}: unit class {u.unit_class}")
            if u.movement != k["move"] or bool(u.mounted) != bool(k["mounted"]):
                bad.append(f"{tag}: move {u.movement}, mounted {u.mounted}")
            if u.growths != {s: int(round(g * 100)) for s, g in zip(KEYS, k["growth"])}:
                bad.append(f"{tag}: growths {u.growths}")
            if len(m.inventory) > CARRY:
                bad.append(f"{tag}: carries {len(m.inventory)}")
            out[key][cls] = {"stats": {s: int(v) for s, v in m.stats.items()}, "hand": m.inventory[0], "inv": list(m.inventory)}
        st.reclass(key, first[0])
        if st.members[key].stats != first[1]:
            bad.append(f"{key}: after every class and back, {first[1]} became {st.members[key].stats}")
    assert not bad, f"{len(bad)} problems, first: {bad[:5]}"
    if dump:
        with open(dump, "w", encoding="utf-8") as f:
            json.dump(out, f)
    return len(roster.CHARACTERS) * len(book)


def test_reclass_refuses_the_unknown():
    st = army()
    assert not st.reclass("nobody", "lancer")
    assert not st.reclass("leif", "no_such_class")


if __name__ == "__main__":
    bad = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            try:
                n = fn(sys.argv[1]) if name == "test_every_character_into_every_class" and len(sys.argv) > 1 else fn()
                print("ok  ", name, f"({n} pairs)" if n else "")
            except Exception as e:  # noqa: BLE001
                bad += 1
                print("FAIL", name, type(e).__name__, str(e)[:600])
    sys.exit(1 if bad else 0)
