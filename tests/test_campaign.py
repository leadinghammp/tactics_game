#!/usr/bin/env python3
"""The belief-driven campaign (python/campaign). Run: python3 tests/test_campaign.py

Data checks (atlas, roster, crossroads, every map), state rules (joins, deaths, lords, divided army, saves),
battle rules (objectives, breakpoint, talk, suspend) and two full headless playthroughs.
"""
import json
import os
import random
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "python"))

from campaign import atlas, crossroads as xr, gear, mapfile, roster, validate  # noqa: E402
from campaign.battle import Battle, clusters, enemy_level  # noqa: E402
from campaign.saves import Run, RunClosed  # noqa: E402
from campaign.sim import play  # noqa: E402
from campaign.state import CampaignState, Outcome  # noqa: E402


# ─── data ───────────────────────────────────────────────────────────────────
def test_atlas_roster_crossroads():
    assert not atlas.check_atlas()
    assert not roster.check_roster()
    assert not xr.check()
    assert len(atlas.CHAPTERS) == 28 and len(atlas.LAYOUTS) == 58


def test_every_map_validates():
    bad = []
    for mid in atlas.LAYOUTS:
        errs, _ = validate.check(mapfile.load(mid))
        if errs:
            bad.append((mid, errs[:2]))
    assert not bad, bad


def test_reused_maps_at_most_two_per_route():
    # design: at most 2 reused maps in one playthrough; check every quadrant/sector combination of routes
    for q in range(4):
        for s in range(8):
            used = [atlas.variant_for(n, q, s).layout for n in range(1, 29)]
            assert len(used) - len(set(used)) <= 2, (q, s)


# ─── state ──────────────────────────────────────────────────────────────────
def test_new_campaign():
    st = CampaignState.new(seed=1)
    assert set(st.in_army()) == {"leif", "brisa", "halden", "corin", "pip", "tamsin", "tobias"}
    assert sorted(st.lords_available()) == ["brisa", "leif"]
    assert st.endings_reachable() >= 4
    assert st.variant().layout == "a1_mill"


def test_death_is_permanent_and_last_lord_ends_the_run():
    st = CampaignState.new(seed=2)
    st.die("tobias")
    assert st.members["tobias"].status == "dead" and "tobias" not in st.belief.ids
    st.die("leif")
    assert not st.game_over
    st.die("brisa")
    assert st.game_over and st.over_reason == "no lord left"


def test_lord_death_passes_the_house():
    st = CampaignState.new(seed=3)
    st.die("leif")
    assert st.houses["arden"].head_uid == "aurelie"


def test_partner_death_moves_the_survivor():
    st = CampaignState.new(seed=4)
    st.supports.add("pip", "tobias", 200)              # rank B
    before = st.unit_xy("pip")
    st.die("tobias")
    assert st.unit_xy("pip") != before


def test_crossroads_join_and_floor():
    st = CampaignState.new(seed=5)
    st.chapter = 2
    st.choose("c1_carry")
    assert "wilhelmina" in st.in_army()
    assert st.endings_reachable() >= 4


def test_divided_never_takes_the_last_lord():
    st = CampaignState.new(seed=6)
    for k in list(st.in_army()):
        if k not in ("leif", "halden", "corin"):
            st.die(k) if k != "leif" else None
    gone = st.resolve_divided("third")
    assert st.lords_available() == ["leif"] and gone != "leif"


def test_state_round_trips():
    st = CampaignState.new(seed=7)
    st.chapter = 2
    st.choose("c1_orders")
    d = json.loads(json.dumps(st.to_dict()))
    st2 = CampaignState.from_dict(d)
    assert st2.in_army() == st.in_army() and st2.net() == st.net() and st2.choices == st.choices


def test_weapon_tiers_follow_the_acts():
    assert [gear.weapon_for("iron_sword", n) for n in (8, 9, 19, 20)] == \
           ["iron_sword", "steel_sword", "steel_sword", "silver_sword"]
    st = CampaignState.new(seed=8)
    st.chapter = 8
    st.advance()
    assert "steel_sword" in st.members["leif"].inventory
    assert enemy_level(1) == 1 and enemy_level(28) == 19


# ─── battle ─────────────────────────────────────────────────────────────────
def test_battle_setup_and_suspend():
    random.seed(1)
    st = CampaignState.new(seed=9)
    b = Battle(st)
    assert len(b.player) == 7 and b.enemy and b.boss is not None
    assert b.exit and all(x == 0 for x, _ in b.exit)          # a1_mill: the west edge
    b.autoplay_player()
    b.end_player_phase()
    b2 = Battle.restore(st, json.loads(json.dumps(b.snapshot())))
    assert [(u.name, u.x, u.y, u.hp) for u in b2.all_units()] == [(u.name, u.x, u.y, u.hp) for u in b.all_units()]


def test_seize_needs_a_lord():
    st = CampaignState.new(seed=10)
    st.chapter = 3
    st.variant = lambda n=None: next(v for v in atlas.chapter(3).variants.values() if v.objective == "seize")
    b = Battle(st, 3)
    x, y = next(iter(b.x_tiles))
    for u in b.player:
        u.x, u.y = -5, -5
    grunt = next(u for u in b.player if not getattr(u, "lord", False))
    grunt.x, grunt.y = x, y
    b.end_player_phase()
    assert b.result is None
    lord = next(u for u in b.player if getattr(u, "lord", False))
    grunt.x, grunt.y = -5, -5
    lord.x, lord.y = x, y
    b.end_player_phase()
    assert b.result == "win"


def test_breakpoint_flee_and_fleeing_kill():
    st = CampaignState.new(seed=11)
    v = next(v for ch in atlas.CHAPTERS for v in ch.variants.values() if "breakpoint" in v.flags)
    n = next(ch.number for ch in atlas.CHAPTERS for vv in ch.variants.values() if vv is v)
    st.variant = lambda m=None: v
    b = Battle(st, n)
    e = next(u for u in b.enemy if u is not b.boss)
    e.hp = 1
    p = b.plan(e)
    assert e.fleeing and p["kind"] in ("move", "leave", "idle")


def test_losing_every_lord_loses_the_battle():
    st = CampaignState.new(seed=12)
    b = Battle(st)
    for u in b.player:
        if getattr(u, "lord", False):
            u.is_alive, u.hp = False, 0
    b.check_now()
    assert b.result == "lose"


def test_clusters():
    assert sorted(map(len, clusters([(0, 0), (0, 1), (5, 5)]))) == [1, 2]


# ─── saves ──────────────────────────────────────────────────────────────────
def test_save_modes():
    root = Path(tempfile.mkdtemp())
    for mode, action in (("normal", "choose"), ("hardcore", "restart"), ("iron", "ended")):
        st = CampaignState.new(mode, seed=13)
        r = Run.new(st, root)
        r.chapter_done(st)
        res = r.game_over(st, "test")
        assert res["action"] == action
        assert bool(r.chapter_saves()) == (mode == "normal")
        if mode == "iron":
            try:
                r.restart()
                assert False, "iron run must close"
            except RunClosed:
                pass


# ─── playthroughs ───────────────────────────────────────────────────────────
def test_full_playthroughs_reach_endings():
    ends = {play(s, t, 0.01)["ending"] for s in range(3) for t in (0, 4)}
    assert 0 in ends and 4 in ends


def test_finish_chapter_applies_outcome():
    st = CampaignState.new(seed=14)
    out = Outcome(won=True, dead=["tobias"], killed={"imperium": 5}, support_points=[("leif", "brisa", 25)])
    st.finish_chapter(out)
    assert st.members["tobias"].status == "dead"
    assert st.supports.rank("leif", "brisa") == 1
    assert st.factions.strength["imperium"] == 80


if __name__ == "__main__":
    bad = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            try:
                fn()
                print("ok  ", name)
            except Exception as e:  # noqa: BLE001
                bad += 1
                print("FAIL", name, type(e).__name__, e)
    sys.exit(1 if bad else 0)
