#!/usr/bin/env python3
"""The built-out classes (python/campaign/class_book.py). Run: python3 tests/test_class_book.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "python"))

import class_tree  # noqa: E402
from campaign import class_book as cb, classes, gear, terrain  # noqa: E402


def test_book_is_sound():
    marks = "".join(t.char for t in terrain.TABLE)
    assert cb.validate(cb.build(), marks) == []


def test_base_classes_are_unchanged():
    """The parity campaigns never promote: base classes must stay exactly as campaign.classes has them."""
    book = cb.build()
    for k, t in classes.PLAYER.items():
        c = book[k]
        assert c["move"] == t.move and c["mounted"] == t.mounted and c["growth"] == list(t.growth)
        assert c["skills"] == []


def test_tree_shape_follows_class_tree():
    book = cb.build()
    assert set(book) == set(class_tree.CLASS_TREE)
    for k, c in book.items():
        node = class_tree.CLASS_TREE[k]
        assert c["tier"] == node.tier and (c["parent"] or None) == node.parent
        if c["tier"]:
            assert c["skills"][:-1] == book[c["parent"]]["skills"]
            assert c["bonus"]["hp"] == cb.PROMOTION_HP[c["tier"]]


def test_every_weapon_kind_has_a_line_at_every_tier():
    from campaign import gear as g
    import items
    kinds = [{cb.kind_of(g.combat_dict(line_items[t])) for line_items in g.TIERS.values()} for t in range(3)]
    for k, c in cb.build().items():
        for w in c["weapons"]:
            assert all(w in kinds[t] for t in range(3)), (k, w)
    assert items  # the catalogue is loaded


def test_no_class_carries_a_dead_skill():
    """Every weapon a skill asks for (its own or inherited) is one the class can hold; staff skills need a staff."""
    for k, c in cb.build().items():
        kinds = set(c["weapons"]) | {e for e, school in cb.SCHOOL.items() if school in c["weapons"]}
        for s in c["skills"]:
            for p in cb.SKILLS[s][2]:
                ws = p.get("weapon")
                if ws is not None:
                    assert kinds & ({ws} if isinstance(ws, str) else set(ws)), (k, s, ws)
                if p["kind"] == "heal":
                    assert "staff" in c["weapons"], (k, s)


def test_late_recruits_bring_their_seals():
    assert gear.seals_for(9) == [] and gear.seals_for(10) == ["master_seal"]
    assert gear.seals_for(20) == ["master_seal", "advanced_seal"]


def test_python_state_promotes_like_godot():
    """campaign.state.promote: the gate, the seal used up, the bonus, the weapon handed to a class that swaps."""
    from campaign.state import CampaignState
    st = CampaignState.new("normal", 3)
    key = next(k for k in st.in_army() if st.members[k].cls == "templar")
    m = st.members[key]
    assert not st.promote(key, "black_rider")                    # level 1, no seal
    m.level = 10
    assert not st.promote(key, "black_rider")                    # no seal
    m.inventory.append("master_seal")
    hp = m.stats["hp"]
    assert st.promote(key, "black_rider")
    assert m.cls == "black_rider" and "master_seal" not in m.inventory
    assert m.stats["hp"] == hp + cb.PROMOTION_HP[1]
    assert gear.combat_dict(m.inventory[0])["type"] == "sword"   # Black Riders carry swords: one is handed over


def test_a_promoted_soldier_switches_the_skill_rules_on():
    import combat
    from campaign.battle import Battle
    from campaign.state import CampaignState
    st = CampaignState.new("normal", 3)
    b = Battle(st)
    assert combat.SKILL_BATTLE is None
    key = next(k for k in st.in_army() if st.members[k].cls == "cavalier")
    st.members[key].level = 10
    st.members[key].inventory.append("master_seal")
    assert st.promote(key, "chevalier")
    b = Battle(st)
    u = next(u for u in b.player if u.campaign_key == key)
    assert combat.SKILL_BATTLE is b and u.cskills == ["duelists_eye"]
    foe = b.enemy[0]
    fc_plain = combat.build_forecast(u, foe)
    fc_skill = combat.build_forecast(u, foe, ctx=b)
    assert fc_skill["crit"] >= fc_plain["crit"] and (fc_skill["hit"] > fc_plain["hit"] or fc_plain["hit"] == 100)


def test_markdown_lists_every_class():
    md = cb.markdown()
    for c in cb.build().values():
        assert f"**{c['name']}**" in md


if __name__ == "__main__":
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            try:
                fn()
                print("ok  ", name)
            except Exception as e:                       # noqa: BLE001
                fails += 1
                print("FAIL", name, repr(e))
    sys.exit(1 if fails else 0)
